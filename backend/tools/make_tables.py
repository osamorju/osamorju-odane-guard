"""Write the Chapter 4 thesis tables (Markdown) from reports/evaluation_report.json.

    python tools/make_tables.py reports
"""
import json
import sys
from pathlib import Path

R = Path(sys.argv[1] if len(sys.argv) > 1 else "reports")
rep = json.loads((R / "evaluation_report.json").read_text())
M = ["decision_tree", "logistic_regression", "random_forest", "xgboost"]
L = {"decision_tree": "Decision Tree", "logistic_regression": "Logistic Regression",
     "random_forest": "Random Forest", "xgboost": "XGBoost"}
pct = lambda v: f"{100 * v:.1f}%"
out = []


def table(title, head, rows):
    out.append(f"\n### {title}\n")
    out.append("| " + " | ".join(head) + " |")
    out.append("|" + "---|" * len(head))
    for r in rows:
        out.append("| " + " | ".join(str(c) for c in r) + " |")


ds = rep["dataset"]
c = ds["composition"]
table("Table 4.1 Dataset composition", ["Category", "Training", "Validation", "Test", "Total"],
      [[k.title(), c["train"][k], c["val"][k], c["test"][k], c["train"][k] + c["val"][k] + c["test"][k]]
       for k in ("legitimate", "phishing")] +
      [["Total", c["train"]["total"], c["val"]["total"], c["test"]["total"], ds["n_emails"]]])

fs = rep["features"]["correlation_summary"]
table("Table 4.3 Feature correlation summary (absolute Pearson r)",
      ["Feature category", "Internal range", "Cross-category range"],
      [[f"{s['category']} ({s['n_features']} features)",
        "%.2f - %.2f" % tuple(s["internal_range"]) if s["internal_range"] else "-",
        "%.2f - %.2f" % tuple(s["cross_range"]) if s["cross_range"] else "-"] for s in fs])
table("Kolmogorov-Smirnov D, ten most discriminative features (Section 4.1.3)", ["Feature", "D", "p"],
      [[k["feature"], f"{k['D']:.3f}", f"{k['p_value']:.2e}"] for k in rep["features"]["ks"][:10]])

for i, m in enumerate(M):
    t = rep["models"][m]["test"]
    table(f"Table 4.{4 + i}a {L[m]} performance metrics", ["Metric", "Phishing", "Legitimate", "Overall"],
          [["Precision", f"{t['phishing']['precision']:.3f}", f"{t['legitimate']['precision']:.3f}", f"{t['overall']['precision_macro']:.3f}"],
           ["Recall", f"{t['phishing']['recall']:.3f}", f"{t['legitimate']['recall']:.3f}", f"{t['overall']['recall_macro']:.3f}"],
           ["F1-score", f"{t['phishing']['f1']:.3f}", f"{t['legitimate']['f1']:.3f}", f"{t['overall']['f1_macro']:.3f}"],
           ["Specificity", f"{t['phishing']['specificity']:.3f}", f"{t['legitimate']['specificity']:.3f}", "-"],
           ["Support", t["support"]["phishing"], t["support"]["legitimate"], t["support"]["total"]],
           ["Accuracy", "-", "-", pct(t["overall"]["accuracy"])],
           ["AUC-ROC", "-", "-", f"{t['overall']['auc_roc']:.3f}"]])
    cm = t["confusion_matrix"]
    table(f"Table 4.{4 + i}b {L[m]} confusion matrix", ["", "Predicted phishing", "Predicted legitimate"],
          [["Actual phishing", f"{cm['TP']} (TP)", f"{cm['FN']} (FN)"],
           ["Actual legitimate", f"{cm['FP']} (FP)", f"{cm['TN']} (TN)"]])

mm = rep["models"]
table("Table 4.8 Comparative accuracy", ["Model", "Training", "Validation", "Test (95% bootstrap CI)", "Std dev (10-fold CV)"],
      [[L[m], pct(mm[m]["train_accuracy"]), pct(mm[m]["validation_accuracy"]),
        f"{pct(mm[m]['test']['overall']['accuracy'])} ({pct(mm[m]['accuracy_ci']['ci_lower'])}-{pct(mm[m]['accuracy_ci']['ci_upper'])})",
        pct(mm[m]["cv"]["std"])] for m in M])
table("Table 4.9 False positive and false negative rates", ["Model", "FPR", "FNR", "FP", "FN"],
      [[L[m], pct(mm[m]["error_rates"]["FPR"]), pct(mm[m]["error_rates"]["FNR"]),
        mm[m]["error_rates"]["FP"], mm[m]["error_rates"]["FN"]] for m in M])
table("Table 4.10 AUC-ROC (DeLong 95% CI) and Youden-optimal threshold",
      ["Model", "AUC-ROC", "CI lower", "CI upper", "Optimal threshold"],
      [[L[m], f"{mm[m]['auc_delong']['auc']:.3f}", f"{mm[m]['auc_delong']['ci_lower']:.3f}",
        f"{mm[m]['auc_delong']['ci_upper']:.3f}", f"{mm[m]['youden_threshold']:.2f}"] for m in M])
table("Table 4.11 Computational performance (model inference only; feature extraction "
      f"{ds['feature_extraction_ms_per_email']:.2f} ms per email, measured separately)",
      ["Model", "Training time (s)", "Prediction (ms/email, single)", "Prediction (ms/email, batch)",
       "Model size (MB)", "Throughput (emails/s)"],
      [[L[m], mm[m]["training_time_s"], mm[m]["timing"]["prediction_ms_per_email_single"],
        mm[m]["timing"]["prediction_ms_per_email_batch"], mm[m].get("model_size_mb", "-"),
        mm[m]["timing"]["throughput_emails_per_s_single"]] for m in M])
mc = rep["pairwise"]["mcnemar"]


def pv(a, b):
    if a == b:
        return "-"
    k = f"{a}__vs__{b}" if f"{a}__vs__{b}" in mc else f"{b}__vs__{a}"
    p = mc[k]["p_value"]
    return "<0.001" if p < 0.001 else f"{p:.3f}"


table("Table 4.12 McNemar's test (p-values)", [""] + [L[m] for m in M], [[L[a]] + [pv(a, b) for b in M] for a in M])
table("Table 4.13 10-fold stratified cross-validation", ["Model", "Mean accuracy", "Std dev", "Min fold", "Max fold", "95% CI"],
      [[L[m], pct(mm[m]["cv"]["mean_accuracy"]), pct(mm[m]["cv"]["std"]), pct(mm[m]["cv"]["min_fold"]),
        pct(mm[m]["cv"]["max_fold"]), "±" + pct(mm[m]["cv"]["ci95_half_width"])] for m in M])
h = rep["pairwise"]["cohens_h_vs_xgboost"]
table("Effect sizes, XGBoost vs other models (Cohen's h on test accuracy)", ["Comparison", "h"],
      [[f"XGBoost vs {L[m]}", f"{h[m]:.3f}"] for m in M[:-1]])

d = rep["deployed_xgboost"]
table(f"Table 4.16 XGBoost confidence levels (deployed: Platt-calibrated, threshold {d['threshold']})",
      ["Confidence range", "Count", "Share", "Accuracy", "Recommended action"],
      [[t["range"], t["count"], pct(t["share"]), pct(t["accuracy"]) if t["accuracy"] is not None else "-",
        t["recommended_action"]] for t in d["confidence_tiers"]])
dt = d["test"]
table("Deployed XGBoost on the test set (calibrated probability, threshold 0.52)", ["Metric", "Value"],
      [["Accuracy", pct(dt["overall"]["accuracy"])], ["Recall (phishing)", pct(dt["phishing"]["recall"])],
       ["Precision (phishing)", pct(dt["phishing"]["precision"])], ["FNR", pct(d["error_rates"]["FNR"])],
       ["FPR", pct(d["error_rates"]["FPR"])], ["AUC-ROC", f"{dt['overall']['auc_roc']:.3f}"]])
if rep.get("global_shap"):
    table("Table 4.17 Top 15 features by mean |SHAP| (XGBoost, test set)", ["Rank", "Feature", "Mean abs. SHAP"],
          [[g["rank"], g["feature"], f"{g['mean_abs_shap']:.3f}"] for g in rep["global_shap"][:15]])
cal = d["calibration"]
table(f"Table 4.23 Calibration (ECE {cal['expected_calibration_error']:.3f}, Brier {cal['brier_score']:.3f})",
      ["Bin", "Count", "Mean predicted", "Observed phishing rate"],
      [[b["bin"], b["count"], f"{b['mean_predicted']:.3f}", f"{b['observed_phishing_rate']:.3f}"] for b in cal["bins"]])

(R / "tables.md").write_text("# Odane Guard - Chapter 4 tables generated from the evaluation report\n" + "\n".join(out) + "\n")
print(f"wrote {R / 'tables.md'}")
