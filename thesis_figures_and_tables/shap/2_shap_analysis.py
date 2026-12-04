"""Step 2: SHAP TreeExplainer analysis of the XGBoost model on the 5% test split (global importance, interactions, local examples) -> shap_results.json."""
from pathlib import Path as _P
ROOT = _P(__file__).resolve().parents[2]   # repository root
HERE = _P(__file__).resolve().parent
import os; os.chdir(HERE); os.makedirs('figs', exist_ok=True)
import pickle, json, numpy as np, pandas as pd, shap, warnings, collections
warnings.filterwarnings('ignore')
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier
df = pd.read_csv(str(ROOT/'dataset'/'features_47.csv'))
names = [c for c in df.columns if c not in ('label','year','source')]
X = df[names].to_numpy(float); y = df.label.to_numpy()
idx = np.arange(len(y))
i_trval, i_test = train_test_split(idx, test_size=0.05, stratify=y, random_state=42)
i_train, i_val = train_test_split(i_trval, test_size=0.15/0.95, stratify=y[i_trval], random_state=42)
sc = pickle.load(open('models/feature_scaler.pkl','rb'))
import glob; xp = [p for p in glob.glob('models/*') if 'xgb' in p.lower() and not p.endswith('.pkl')][0]
m = XGBClassifier(); m.load_model(xp)
Xs = sc.transform(X); Xt = Xs[i_test]; yt = y[i_test]; Xraw = X[i_test]
expl = shap.TreeExplainer(m)
sv = expl.shap_values(Xt); base = float(np.ravel(expl.expected_value)[0])
p = m.predict_proba(Xt)[:,1]
cat = {}
for j,n in enumerate(names): cat[n] = 'Header-based' if j<12 else 'Content-based' if j<23 else 'URL-based' if j<37 else 'Linguistic'
imp = np.abs(sv).mean(0); order = np.argsort(-imp)
tot = imp.sum()
top = [{'rank':k+1,'feature':names[i],'cat':cat[names[i]],'mean_abs':float(imp[i]),
        'mean_phish':float(sv[yt==1,i].mean()),'mean_legit':float(sv[yt==0,i].mean())} for k,i in enumerate(order[:15])]
catsum = collections.defaultdict(float)
for j,n in enumerate(names): catsum[cat[n]] += imp[j]
res = {'base_logodds':base,'base_prob':float(1/(1+np.exp(-base))),'total_imp':float(tot),'top15':top,
       'cat_share':{k:float(v/tot) for k,v in catsum.items()},
       'top15_share':float(imp[order[:15]].sum()/tot),'n_test':int(len(yt)),
       'zero_features':[names[j] for j in range(47) if imp[j]==0]}
# interactions
iv = expl.shap_interaction_values(Xt)
M = np.abs(iv).mean(0); np.fill_diagonal(M, 0)
pairs = sorted([(M[a,b]+M[b,a], names[a], names[b]) for a in range(47) for b in range(a+1,47)], reverse=True)[:5]
res['interactions'] = [{'pair':[a,b],'mean_abs':float(v)} for v,a,b in pairs]
# signed mean interaction for those pairs
for d in res['interactions']:
    a,b = names.index(d['pair'][0]), names.index(d['pair'][1])
    d['mean_signed'] = float((iv[:,a,b]+iv[:,b,a]).mean())
# examples
def ex(i):
    contrib = sorted([(sv[i,j], names[j], Xraw[i,j]) for j in range(47)], key=lambda t:-abs(t[0]))
    return {'test_idx':int(i),'dataset_row':int(i_test[i]),'y':int(yt[i]),'p':float(p[i]),'logodds':float(base+sv[i].sum()),
            'top':[{'feature':n,'value':float(v),'shap':float(s)} for s,n,v in contrib[:7]],'source':df.source.iloc[i_test[i]]}
ph = np.where(yt==1)[0]; lg = np.where(yt==0)[0]
# Ex1: confident phishing that has urls & urgency (typical)
c1 = [i for i in ph if p[i]>0.99 and Xraw[i,names.index('url_count')]>0 and Xraw[i,names.index('urgency_keyword_count')]>0]
e1 = c1[np.argsort([-p[i] for i in c1])[len(c1)//2]] if c1 else ph[np.argmax(p[ph])]
# Ex2: least-confident correctly classified phishing
cc = [i for i in ph if p[i]>=0.5]; e2 = cc[int(np.argmin([p[i] for i in cc]))]
# Ex3: legitimate with urgency or account terms, correctly classified, most phishing-like
c3 = [i for i in lg if p[i]<0.5 and (Xraw[i,names.index('urgency_keyword_count')]>0 or Xraw[i,names.index('account_term_count')]>0)]
e3 = c3[int(np.argmax([p[i] for i in c3]))] if c3 else lg[0]
res['examples'] = [ex(e1), ex(e2), ex(e3)]
# errors
res['errors'] = [ex(i) for i in range(len(yt)) if (p[i]>=0.5)!=yt[i]]
# decision path stats
b = m.get_booster(); tdf = b.trees_to_dataframe()
ntrees = tdf.Tree.nunique()
depths=[]; roots=collections.Counter(); second=collections.Counter()
fmap = {f'f{j}':names[j] for j in range(47)}
for t,g in tdf.groupby('Tree'):
    g=g.set_index('ID'); 
    def depth(nid,d=0):
        r=g.loc[nid]
        if r.Feature=='Leaf': return d
        return max(depth(r.Yes,d+1),depth(r.No,d+1))
    depths.append(depth(f'{t}-0'))
    r=g.loc[f'{t}-0']; roots[fmap.get(r.Feature,r.Feature)]+=1
    for c in (r.Yes,r.No):
        rc=g.loc[c]
        if rc.Feature!='Leaf': second[fmap.get(rc.Feature,rc.Feature)]+=1
leaves = m.apply(Xt)  # leaf index per tree
# path length: depth of reached leaf per tree
leafdepth={}
for t,g in tdf.groupby('Tree'):
    g=g.set_index('ID'); stack=[(f'{t}-0',0)]
    while stack:
        nid,d=stack.pop(); r=g.loc[nid]
        if r.Feature=='Leaf': leafdepth[(t,int(r.Node))]=d
        else: stack+= [(r.Yes,d+1),(r.No,d+1)]
pl = np.mean([leafdepth[(t,int(leaves[i,t]))] for i in range(len(yt)) for t in range(leaves.shape[1])])
nleaves = tdf[tdf.Feature=='Leaf'].groupby('Tree').size().mean()
res['trees'] = {'n_trees':int(ntrees),'n_trees_used':int(leaves.shape[1]),'max_depth_param':8,'mean_depth':float(np.mean(depths)),'mean_leaves':float(nleaves),
                'mean_path':float(pl),'roots':roots.most_common(3),'second':second.most_common(3),'n_root_trees':int(sum(roots.values())),'n_second':int(sum(second.values()))}
json.dump(res, open('shap_results.json','w'), indent=1, default=float)
np.save('sv.npy', sv); np.save('xt_raw.npy', Xraw); np.save('p.npy', p); np.save('yt.npy', yt)
print(json.dumps({k:res[k] for k in ['base_prob','top15_share','cat_share','zero_features','interactions','trees']}, indent=1, default=float))
for t in top: print(t)
for e in res['examples']: print(e['source'],e['y'],round(e['p'],4),[(d['feature'],d['value'],round(d['shap'],3)) for d in e['top']])
print('errors:'); [print(e['source'],e['y'],round(e['p'],3),[(d['feature'],d['value'],round(d['shap'],2)) for d in e['top'][:5]]) for e in res['errors']]
