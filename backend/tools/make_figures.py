"""Draw the Chapter 4 figures from the training outputs in reports/.

    python tools/make_figures.py reports          -> reports/figures/*.png

Figure 4.3  box plots of the ten most discriminative features, by class
Figure 4.4  47 x 47 correlation heatmap (hierarchically clustered)
Figure 4.5  training / validation / test accuracy with bootstrap CIs
Figure 4.6  FPR and FNR per model
Figure 4.7  ROC curves of the four models
Figure 4.8  accuracy vs prediction latency (marker area = model size)
Figure 4.9  distribution of XGBoost confidence with accuracy per bin
Figure 4.10 top 15 features by mean |SHAP|
Figure 4.12 calibration (reliability) plot
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.cluster.hierarchy import linkage, leaves_list
from sklearn.metrics import roc_curve

R = Path(sys.argv[1] if len(sys.argv) > 1 else "reports")
F = R / "figures"; F.mkdir(exist_ok=True)
rep = json.loads((R / "evaluation_report.json").read_text())
M = ["decision_tree", "logistic_regression", "random_forest", "xgboost"]
L = {"decision_tree": "Decision Tree", "logistic_regression": "Logistic Regression",
     "random_forest": "Random Forest", "xgboost": "XGBoost"}
COL = {"decision_tree": "#9CA3AF", "logistic_regression": "#60A5FA", "random_forest": "#34D399", "xgboost": "#D97706"}
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 220})
mm = rep["models"]


def save(fig, name):
    fig.savefig(F / name, bbox_inches="tight"); plt.close(fig)


feats = pd.read_csv(R / "features_47_train.csv")
names = [c for c in feats.columns if c != "label"]
y = feats["label"].values

# 4.3
top = [k["feature"] for k in rep["features"]["ks"][:10]]
D = {k["feature"]: k["D"] for k in rep["features"]["ks"]}
fig, axes = plt.subplots(2, 5, figsize=(14, 6.2))
for ax, f in zip(axes.flat, top):
    b = ax.boxplot([feats.loc[y == 0, f], feats.loc[y == 1, f]], patch_artist=True, widths=.6,
                   flierprops=dict(markersize=2, alpha=.4))
    ax.set_xticks([1, 2]); ax.set_xticklabels(["Legitimate", "Phishing"])
    for p, c in zip(b["boxes"], ["#93C5FD", "#F59E0B"]):
        p.set_facecolor(c)
    ax.set_title(f"{f}\nD = {D[f]:.2f}", fontsize=9)
fig.tight_layout(); save(fig, "fig4_3_feature_boxplots.png")

# 4.4
C = pd.read_csv(R / "tableD1_correlation.csv", index_col=0)
order = leaves_list(linkage(1 - C.abs().fillna(0).values, "average"))
Co = C.iloc[order, order]
fig, ax = plt.subplots(figsize=(13, 11.5))
im = ax.imshow(Co.values, cmap="RdBu_r", vmin=-1, vmax=1)
ax.set_xticks(range(len(Co))); ax.set_xticklabels(Co.columns, rotation=90, fontsize=7)
ax.set_yticks(range(len(Co))); ax.set_yticklabels(Co.index, fontsize=7)
fig.colorbar(im, ax=ax, fraction=.04, label="Pearson r"); save(fig, "fig4_4_correlation_heatmap.png")

# 4.5
fig, ax = plt.subplots(figsize=(8.2, 4.6)); x = np.arange(4); w = .26
for j, (key, lab, a) in enumerate([("train_accuracy", "Training", .45), ("validation_accuracy", "Validation", .7), (None, "Test", 1)]):
    v = [100 * (mm[m][key] if key else mm[m]["test"]["overall"]["accuracy"]) for m in M]
    ax.bar(x + (j - 1) * w, v, w * .92, color=[matplotlib.colors.to_rgba(COL[m], a) for m in M], label=lab)
    if key is None:
        lo = [100 * mm[m]["accuracy_ci"]["ci_lower"] for m in M]; hi = [100 * mm[m]["accuracy_ci"]["ci_upper"] for m in M]
        ax.errorbar(x + w, v, yerr=[np.array(v) - lo, np.array(hi) - v], fmt="none", ecolor="k", capsize=3)
ax.set_xticks(x); ax.set_xticklabels([L[m] for m in M]); ax.set_ylabel("Accuracy (%)"); ax.legend(frameon=False)
save(fig, "fig4_5_accuracy.png")

# 4.6
fig, ax = plt.subplots(figsize=(8.2, 4.2))
ax.bar(x - .18, [100 * mm[m]["error_rates"]["FPR"] for m in M], .35, color="#93C5FD", label="FPR")
ax.bar(x + .18, [100 * mm[m]["error_rates"]["FNR"] for m in M], .35, color="#F59E0B", label="FNR")
ax.axhline(5, ls="--", c="grey", lw=1); ax.set_xticks(x); ax.set_xticklabels([L[m] for m in M])
ax.set_ylabel("Error rate (%)"); ax.legend(frameon=False); save(fig, "fig4_6_error_rates.png")

# 4.7
s = pd.read_csv(R / "test_scores.csv")
fig, ax = plt.subplots(figsize=(6.5, 5.5))
for m, col in zip(M, ["p_dt", "p_lr", "p_rf", "p_xgb"]):
    fpr, tpr, _ = roc_curve(s.y_true, s[col]); a = mm[m]["auc_delong"]
    ax.plot(fpr, tpr, color=COL[m], lw=1.8, label=f"{L[m]} (AUC = {a['auc']:.3f})")
ax.plot([0, 1], [0, 1], "--", c="grey", lw=1, label="Random classifier")
ax.set_xlabel("False positive rate"); ax.set_ylabel("True positive rate"); ax.legend(frameon=False, fontsize=8.5)
save(fig, "fig4_7_roc.png")

# 4.8
fig, ax = plt.subplots(figsize=(7.6, 4.6))
for m in M:
    lat = mm[m]["timing"]["prediction_ms_per_email_single"]; acc = 100 * mm[m]["test"]["overall"]["accuracy"]
    ax.scatter(lat, acc, s=60 + 6 * mm[m].get("model_size_mb", 1), color=COL[m], edgecolor="k", lw=.5)
    ax.annotate(f"{L[m]}\n{acc:.1f}%, {lat:.2f} ms", (lat, acc), xytext=(8, 0), textcoords="offset points", fontsize=8.5)
ax.axvline(5, ls="--", c="grey", lw=1); ax.set_xlabel("Prediction latency per email (ms, model inference only)")
ax.set_ylabel("Test accuracy (%)"); save(fig, "fig4_8_accuracy_latency.png")

# 4.9 / 4.12
p = s["p_xgb_calibrated"].values; yt = s.y_true.values
pred = (p >= rep["deployed_xgboost"]["threshold"]).astype(int)
conf = np.where(pred == 1, p, 1 - p)
fig, ax = plt.subplots(figsize=(8, 4)); bins = np.linspace(.5, 1, 11)
ax.hist(conf, bins=bins, color="#93C5FD", edgecolor="white"); ax.set_xlabel("Confidence in predicted class"); ax.set_ylabel("Emails")
ax2 = ax.twinx(); mids, accs = [], []
for lo_, hi_ in zip(bins[:-1], bins[1:]):
    k = (conf >= lo_) & (conf <= hi_)
    if k.sum():
        mids.append((lo_ + hi_) / 2); accs.append((pred[k] == yt[k]).mean())
ax2.plot(mids, accs, "o-", color="#D97706"); ax2.set_ylabel("Accuracy"); ax2.set_ylim(0, 1.02)
save(fig, "fig4_9_confidence.png")
cal = rep["deployed_xgboost"]["calibration"]["bins"]
fig, ax = plt.subplots(figsize=(5.5, 5))
ax.plot([0, 1], [0, 1], "--", c="grey", label="Perfect calibration")
ax.plot([b["mean_predicted"] for b in cal], [b["observed_phishing_rate"] for b in cal], "o-", color="#D97706", label="XGBoost (Platt)")
ax.set_xlabel("Mean predicted probability"); ax.set_ylabel("Observed phishing rate"); ax.legend(frameon=False)
save(fig, "fig4_12_calibration.png")

# 4.10
g = rep.get("global_shap", [])[:15][::-1]
if g:
    fig, ax = plt.subplots(figsize=(8, 5.5))
    ax.barh([e["feature"] for e in g], [e["mean_abs_shap"] for e in g], color="#D97706")
    ax.set_xlabel("Mean |SHAP value| (XGBoost, test set)"); save(fig, "fig4_10_shap.png")
print(f"figures written to {F}")
