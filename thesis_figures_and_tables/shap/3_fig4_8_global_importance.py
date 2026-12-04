"""Step 3: Figure 4.8 (mean |SHAP| of the 15 most important features)."""
from pathlib import Path as _P
ROOT = _P(__file__).resolve().parents[2]   # repository root
HERE = _P(__file__).resolve().parent
import os; os.chdir(HERE); os.makedirs('figs', exist_ok=True)
import json, numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, shap
from PIL import Image
r=json.load(open('shap_results.json'))
names=[c for c in pd.read_csv(str(ROOT/'dataset'/'features_47.csv'),nrows=1).columns if c not in('label','year','source')]
col={'Header-based':'#1f5f99','Content-based':'#d9822b','URL-based':'#3a9a5b','Linguistic':'#8e5bb5'}
top=r['top15'][::-1]
fig,ax=plt.subplots(figsize=(10,5.67),dpi=200)
ax.barh([t['feature'] for t in top],[t['mean_abs'] for t in top],color=[col[t['cat']] for t in top])
for i,t in enumerate(top): ax.text(t['mean_abs']+0.03,i,f"{t['mean_abs']:.2f}",va='center',fontsize=8)
ax.set_xlabel('Mean |SHAP value| (log-odds; average contribution to the XGBoost output, 702 test emails)')
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=v,label=k) for k,v in col.items()],title='Feature category',loc='lower right',fontsize=8,title_fontsize=8)
ax.spines[['top','right']].set_visible(False); ax.set_xlim(0,max(t['mean_abs'] for t in top)*1.12)
plt.tight_layout(); plt.savefig('figs/fig4_8.png'); plt.close()
