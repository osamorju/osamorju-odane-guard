"""Step 4: Figures 4.9a-c (waterfall-style local explanations for the three examples)."""
from pathlib import Path as _P
ROOT = _P(__file__).resolve().parents[2]   # repository root
HERE = _P(__file__).resolve().parent
import os; os.chdir(HERE); os.makedirs('figs', exist_ok=True)
import json, numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
r=json.load(open('shap_results.json'))
names=[c for c in pd.read_csv(str(ROOT/'dataset'/'features_47.csv'),nrows=1).columns if c not in('label','year','source')]
sv=np.load('sv.npy'); X=np.load('xt_raw.npy'); base=r['base_logodds']
titles=['Example 1: phishing email','Example 2: phishing email (lowest-confidence correct detection)','Example 3: legitimate email with phishing-like content']
def fmt(v): return f'{int(v)}' if abs(v-round(v))<1e-9 else f'{v:.2f}'
for k,e in enumerate(r['examples']):
    i=e['test_idx']; order=np.argsort(-np.abs(sv[i]))[:8]
    rest=sv[i].sum()-sv[i][order].sum()
    labels=[f'{names[j]} = {fmt(X[i,j])}' for j in order]+['other 39 features']
    vals=list(sv[i][order])+[rest]
    fig,ax=plt.subplots(figsize=(10,4.2),dpi=200)
    cum=base; ys=np.arange(len(vals))[::-1]
    for y,lab,v in zip(ys,labels,vals):
        ax.barh(y,v,left=cum,color='#d62728' if v>0 else '#1f77b4',height=0.6)
        ax.text(cum+v+(0.08 if v>0 else -0.08),y,f'{v:+.2f}',va='center',ha='left' if v>0 else 'right',fontsize=8)
        cum+=v
    ax.set_yticks(ys); ax.set_yticklabels(labels,fontsize=8.5)
    ax.axvline(base,color='grey',ls='--',lw=1); ax.axvline(cum,color='black',lw=1)
    p=1/(1+np.exp(-cum))
    ax.set_xlabel(f'Model output (log-odds).  Base value {base:.2f} (p = {1/(1+np.exp(-base)):.2f})  ->  final {cum:.2f} (p = {p:.4f})',fontsize=9)
    ax.set_title(titles[k],fontsize=10); ax.spines[['top','right']].set_visible(False)
    lo=min(base,min(np.cumsum([base]+vals)))-1; hi=max(base,max(np.cumsum([base]+vals)))+1; ax.set_xlim(lo,hi)
    plt.tight_layout(); plt.savefig(f'figs/fig4_9{"abc"[k]}.png'); plt.close()
    im=Image.open(f'figs/fig4_9{"abc"[k]}.png').convert('RGB'); im.save(f'figs/fig4_9{"abc"[k]}.jpg',quality=92); print(im.size, round(cum,3), round(p,4))
