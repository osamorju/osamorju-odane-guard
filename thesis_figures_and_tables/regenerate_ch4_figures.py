"""Regenerate the data-dependent Chapter 4 outputs of the thesis from the real
47-feature dataset and model scores.

Usage
  python regenerate_ch4_figures.py --features features_47.csv \
        [--scores test_scores.csv] [--xgb xgb_model.json] [--out ch4_outputs]

features_47.csv : one row per email, the 47 columns named exactly as in
                  Table 3.1 of the thesis, plus a column `label` (1 = phishing,
                  0 = legitimate). Use the TRAINING split for correlations.
test_scores.csv : held-out test set, columns y_true, p_dt, p_lr, p_rf, p_xgb
                  (predicted phishing probability of each model).
xgb_model.json  : the trained XGBoost model (booster.save_model('xgb_model.json')),
                  used to recompute SHAP importance (Table 4.17 / Figure 4.10).

Outputs (in --out)
  fig4_3_boxplots.png          Figure 4.3  (top-10 features by KS D, per class)
  fig4_4_heatmap.png           Figure 4.4  (47 x 47 clustered correlation heatmap)
  tableD1_correlation.csv      Appendix D, Table D.1 (full matrix)
  table4_3_summary.csv         Table 4.3   (within / cross-category ranges)
  ks_statistics.csv            D and p for all 47 features (text of Section 4.1.3)
  fig4_7_roc.png               Figure 4.7  (full ROC curves)       [--scores]
  table4_10_auc.csv            AUC with DeLong-style bootstrap CI  [--scores]
  table4_17_shap.csv, fig4_10_shap.png                             [--xgb]
"""
import argparse, os, itertools
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.stats import ks_2samp
from scipy.cluster.hierarchy import linkage, leaves_list

GROUPS = {
 'Header-based': ['spf_pass', 'dkim_pass', 'dmarc_pass', 'reply_to_mismatch', 'sender_free_provider',
                  'sender_domain_length', 'sender_domain_entropy', 'sender_domain_digits', 'received_hops',
                  'has_x_mailer', 'has_display_name', 'has_return_path'],
 'Content-based': ['body_length', 'subject_length', 'word_count', 'has_html', 'html_tag_density',
                   'urgency_keyword_count', 'account_term_count', 'currency_mentions', 'attachment_mentioned',
                   'exclamation_count', 'question_count'],
 'URL-based': ['url_count', 'unique_domain_count', 'avg_url_length', 'max_url_length', 'ip_based_url_count',
               'suspicious_tld_count', 'url_at_symbol_count', 'https_url_count', 'http_url_count',
               'avg_domain_entropy', 'url_special_char_density', 'url_shortener_count', 'url_dense_flag',
               'max_subdomain_depth'],
 'Linguistic': ['readability_score', 'type_token_ratio', 'avg_word_length', 'sentence_count', 'caps_word_ratio',
                'first_person_pronoun_count', 'second_person_pronoun_count', 'long_token_density',
                'body_entropy', 'negative_sentiment_term_count']}
FEATURES = [f for g in GROUPS.values() for f in g]
assert len(FEATURES) == 47
plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False, 'savefig.dpi': 250})

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--features', required=True); ap.add_argument('--scores'); ap.add_argument('--xgb')
    ap.add_argument('--out', default='ch4_outputs'); a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    df = pd.read_csv(a.features)
    missing = [f for f in FEATURES + ['label'] if f not in df.columns]
    if missing: raise SystemExit('missing columns: %s' % missing)
    X, y = df[FEATURES].astype(float), df['label'].astype(int)

    # ---- KS statistics and Figure 4.3
    ks = []
    for f in FEATURES:
        r = ks_2samp(X.loc[y == 0, f], X.loc[y == 1, f]); ks.append((f, r.statistic, r.pvalue))
    ks = pd.DataFrame(ks, columns=['feature', 'D', 'p']).sort_values('D', ascending=False)
    ks.to_csv(f'{a.out}/ks_statistics.csv', index=False)
    top = ks.head(10)['feature'].tolist()
    fig, axes = plt.subplots(2, 5, figsize=(14, 6.2))
    for ax, f in zip(axes.flat, top):
        data = [X.loc[y == 0, f], X.loc[y == 1, f]]
        b = ax.boxplot(data, patch_artist=True, widths=.6,
                       flierprops=dict(markersize=2, alpha=.4))
        ax.set_xticks([1, 2]); ax.set_xticklabels(['Legitimate', 'Phishing'])
        for patch, c in zip(b['boxes'], ['#93C5FD', '#F59E0B']): patch.set_facecolor(c)
        d_ = ks.set_index('feature').loc[f, 'D']
        ax.set_title(f'{f}\nD = {d_:.2f}', fontsize=9)
    fig.tight_layout(); fig.savefig(f'{a.out}/fig4_3_boxplots.png', bbox_inches='tight'); plt.close(fig)

    # ---- correlation matrix, Figure 4.4, Table 4.3, Table D.1
    C = X.corr(method='pearson')
    C.round(3).to_csv(f'{a.out}/tableD1_correlation.csv')
    order = leaves_list(linkage(1 - C.abs().fillna(0).values, 'average'))
    Co = C.iloc[order, order]
    fig, ax = plt.subplots(figsize=(13, 11.5))
    im = ax.imshow(Co.values, cmap='RdBu_r', vmin=-1, vmax=1)
    ax.set_xticks(range(47)); ax.set_xticklabels(Co.columns, rotation=90, fontsize=7)
    ax.set_yticks(range(47)); ax.set_yticklabels(Co.index, fontsize=7)
    fig.colorbar(im, ax=ax, fraction=.04, label='Pearson r')
    fig.savefig(f'{a.out}/fig4_4_heatmap.png', bbox_inches='tight'); plt.close(fig)
    rows = []
    for g, fs in GROUPS.items():
        within = [abs(C.loc[i, j]) for i, j in itertools.combinations(fs, 2) if not np.isnan(C.loc[i, j])]
        cross = [abs(C.loc[i, j]) for i in fs for j in FEATURES if j not in fs and not np.isnan(C.loc[i, j])]
        rows.append((f'{g} ({len(fs)} features)', f'{min(within):.2f} - {max(within):.2f}',
                     f'{min(cross):.2f} - {max(cross):.2f}', f'{np.median(within):.2f}', f'{np.median(cross):.2f}'))
    pd.DataFrame(rows, columns=['Feature category', 'Internal |r| range', 'Cross-category |r| range',
                                'Internal median |r|', 'Cross median |r|']).to_csv(f'{a.out}/table4_3_summary.csv', index=False)

    # ---- ROC curves (Figure 4.7) and AUC CIs
    if a.scores:
        from sklearn.metrics import roc_curve, roc_auc_score
        s = pd.read_csv(a.scores)
        names = {'p_dt': 'Decision Tree', 'p_lr': 'Logistic Regression', 'p_rf': 'Random Forest', 'p_xgb': 'XGBoost'}
        cols = {'p_dt': '#9CA3AF', 'p_lr': '#60A5FA', 'p_rf': '#34D399', 'p_xgb': '#D97706'}
        rng = np.random.default_rng(42); out = []
        fig, ax = plt.subplots(figsize=(6.5, 5.5))
        for c, n in names.items():
            fpr, tpr, _ = roc_curve(s.y_true, s[c]); auc = roc_auc_score(s.y_true, s[c])
            bs = []
            for _ in range(1000):
                i = rng.integers(0, len(s), len(s))
                if s.y_true.iloc[i].nunique() == 2: bs.append(roc_auc_score(s.y_true.iloc[i], s[c].iloc[i]))
            lo, hi = np.percentile(bs, [2.5, 97.5]); out.append((n, auc, lo, hi))
            ax.plot(fpr, tpr, color=cols[c], lw=1.8, label=f'{n} (AUC = {auc:.3f})')
        ax.plot([0, 1], [0, 1], '--', color='grey', lw=1, label='Random classifier (AUC = 0.50)')
        ax.set_xlabel('False positive rate'); ax.set_ylabel('True positive rate'); ax.legend(frameon=False, fontsize=8.5)
        fig.savefig(f'{a.out}/fig4_7_roc.png', bbox_inches='tight'); plt.close(fig)
        pd.DataFrame(out, columns=['Model', 'AUC', 'CI lower', 'CI upper']).to_csv(f'{a.out}/table4_10_auc.csv', index=False)

    # ---- SHAP importance (Table 4.17 / Figure 4.10)
    if a.xgb:
        import xgboost as xgb, shap
        booster = xgb.Booster(); booster.load_model(a.xgb)
        sv = shap.TreeExplainer(booster).shap_values(X)
        imp = pd.Series(np.abs(sv).mean(0), index=FEATURES).sort_values(ascending=False)
        imp.round(4).to_csv(f'{a.out}/table4_17_shap.csv', header=['mean_abs_shap'])
        t = imp.head(15)[::-1]
        fig, ax = plt.subplots(figsize=(8, 5.5)); ax.barh(t.index, t.values, color='#D97706')
        ax.set_xlabel('Mean |SHAP value|'); fig.savefig(f'{a.out}/fig4_10_shap.png', bbox_inches='tight'); plt.close(fig)
    print('outputs written to', a.out)

if __name__ == '__main__':
    main()
