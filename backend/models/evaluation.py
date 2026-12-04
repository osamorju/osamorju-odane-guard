"""
Odane Guard - Evaluation statistics for Chapter 4 of the thesis.

All functions take arrays of true labels (1 = phishing) and predicted scores or
labels from the held-out test set and return plain dictionaries, so that the
numbers reported in the thesis tables can be regenerated exactly:

  per_class_metrics      Tables 4.4a-4.7a and 4.4b-4.7b (metrics, confusion matrix)
  error_rates            Table 4.9 (FPR, FNR)
  bootstrap_accuracy_ci  Figure 4.5 error bars (1,000 resamples)
  delong_auc_ci          Table 4.10 (AUC with DeLong 95% CI)
  delong_test            pairwise AUC comparison (DeLong)
  youden_threshold       Table 4.10 (optimal threshold)
  mcnemar                Table 4.12 (pairwise McNemar p-values)
  cohens_h               effect sizes (Section 4.4.2.1)
  confidence_tiers       Table 4.16 (confidence bands and accuracy)
  calibration            Table 4.23 / Figure 4.12 (reliability, ECE, Brier)
"""

from __future__ import annotations
import math
import numpy as np
from scipy import stats
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
                             roc_auc_score, roc_curve, confusion_matrix, brier_score_loss)


def per_class_metrics(y, y_pred, y_score) -> dict:
    tn, fp, fn, tp = confusion_matrix(y, y_pred, labels=[0, 1]).ravel()
    out = {"confusion_matrix": {"TP": int(tp), "FN": int(fn), "FP": int(fp), "TN": int(tn)},
           "support": {"phishing": int(tp + fn), "legitimate": int(tn + fp), "total": int(len(y))}}
    for cls, name in ((1, "phishing"), (0, "legitimate")):
        out[name] = {
            "precision": float(precision_score(y, y_pred, pos_label=cls, zero_division=0)),
            "recall": float(recall_score(y, y_pred, pos_label=cls, zero_division=0)),
            "f1": float(f1_score(y, y_pred, pos_label=cls, zero_division=0)),
        }
    out["phishing"]["specificity"] = out["legitimate"]["recall"]
    out["legitimate"]["specificity"] = out["phishing"]["recall"]
    out["overall"] = {
        "accuracy": float(accuracy_score(y, y_pred)),
        "precision_macro": float(precision_score(y, y_pred, average="macro", zero_division=0)),
        "recall_macro": float(recall_score(y, y_pred, average="macro", zero_division=0)),
        "f1_macro": float(f1_score(y, y_pred, average="macro", zero_division=0)),
        "auc_roc": float(roc_auc_score(y, y_score)),
    }
    return out


def error_rates(y, y_pred) -> dict:
    tn, fp, fn, tp = confusion_matrix(y, y_pred, labels=[0, 1]).ravel()
    return {"FPR": fp / max(1, fp + tn), "FNR": fn / max(1, fn + tp), "FP": int(fp), "FN": int(fn)}


def bootstrap_accuracy_ci(y, y_pred, n_iter=1000, seed=42) -> dict:
    correct = (np.asarray(y) == np.asarray(y_pred)).astype(float)
    rng = np.random.default_rng(seed)
    accs = [correct[rng.integers(0, len(correct), len(correct))].mean() for _ in range(n_iter)]
    lo, hi = np.percentile(accs, [2.5, 97.5])
    return {"accuracy": float(correct.mean()), "ci_lower": float(lo), "ci_upper": float(hi), "iterations": n_iter}


# ---- DeLong (fast implementation after Sun & Xu, 2014) ---------------------
def _midrank(x):
    order = np.argsort(x)
    xs = x[order]
    n = len(x)
    t = np.zeros(n)
    i = 0
    while i < n:
        j = i
        while j < n and xs[j] == xs[i]:
            j += 1
        t[i:j] = 0.5 * (i + j - 1) + 1
        i = j
    out = np.empty(n)
    out[order] = t
    return out


def _delong_core(y, scores_list):
    y = np.asarray(y)
    pos, neg = scores_list[:, y == 1], scores_list[:, y == 0]
    m, n = pos.shape[1], neg.shape[1]
    k = scores_list.shape[0]
    tx = np.array([_midrank(pos[r]) for r in range(k)])
    ty = np.array([_midrank(neg[r]) for r in range(k)])
    tz = np.array([_midrank(np.concatenate([pos[r], neg[r]])) for r in range(k)])
    aucs = tz[:, :m].sum(axis=1) / m / n - (m + 1.0) / 2.0 / n
    v01 = (tz[:, :m] - tx) / n
    v10 = 1.0 - (tz[:, m:] - ty) / m
    sx = np.atleast_2d(np.cov(v01))
    sy = np.atleast_2d(np.cov(v10))
    return aucs, sx / m + sy / n


def delong_auc_ci(y, score, alpha=0.95) -> dict:
    aucs, cov = _delong_core(y, np.asarray([score], dtype=float))
    auc, se = float(aucs[0]), float(math.sqrt(max(cov[0, 0], 0.0)))
    z = stats.norm.ppf(1 - (1 - alpha) / 2)
    return {"auc": auc, "ci_lower": max(0.0, auc - z * se), "ci_upper": min(1.0, auc + z * se), "se": se}


def delong_test(y, score_a, score_b) -> dict:
    aucs, cov = _delong_core(y, np.asarray([score_a, score_b], dtype=float))
    var = cov[0, 0] + cov[1, 1] - 2 * cov[0, 1]
    z = (aucs[0] - aucs[1]) / math.sqrt(var) if var > 0 else 0.0
    return {"auc_a": float(aucs[0]), "auc_b": float(aucs[1]), "z": float(z),
            "p_value": float(2 * stats.norm.sf(abs(z)))}


def youden_threshold(y, score) -> float:
    fpr, tpr, thr = roc_curve(y, score)
    return float(thr[int(np.argmax(tpr - fpr))])


def mcnemar(y, pred_a, pred_b) -> dict:
    a_ok, b_ok = (np.asarray(pred_a) == y), (np.asarray(pred_b) == y)
    b = int(np.sum(a_ok & ~b_ok)); c = int(np.sum(~a_ok & b_ok))
    if b + c == 0:
        return {"b": b, "c": c, "statistic": 0.0, "p_value": 1.0, "method": "no discordant pairs"}
    if b + c < 25:
        p = float(min(1.0, 2 * stats.binom.cdf(min(b, c), b + c, 0.5)))
        return {"b": b, "c": c, "statistic": float(min(b, c)), "p_value": p, "method": "exact binomial"}
    chi2 = (abs(b - c) - 1) ** 2 / (b + c)
    return {"b": b, "c": c, "statistic": float(chi2), "p_value": float(stats.chi2.sf(chi2, 1)),
            "method": "chi-square with continuity correction"}


def cohens_h(p1: float, p2: float) -> float:
    return float(2 * math.asin(math.sqrt(p1)) - 2 * math.asin(math.sqrt(p2)))


def confidence_tiers(y, prob, threshold, bands=(0.90, 0.70)) -> list[dict]:
    y = np.asarray(y); prob = np.asarray(prob)
    pred = (prob >= threshold).astype(int)
    conf = np.where(pred == 1, prob, 1 - prob)
    hi, md = bands
    tiers = [(">%.2f (High)" % hi, conf > hi, "Automated processing"),
             ("%.2f-%.2f (Medium)" % (md, hi), (conf > md) & (conf <= hi), "Optional human review"),
             ("<=%.2f (Low)" % md, conf <= md, "Mandatory human review")]
    out = []
    for name, mask, action in tiers:
        n = int(mask.sum())
        out.append({"range": name, "count": n, "share": n / max(1, len(y)),
                    "accuracy": float((pred[mask] == y[mask]).mean()) if n else None,
                    "recommended_action": action})
    return out


def calibration(y, prob, n_bins=10) -> dict:
    y = np.asarray(y); prob = np.asarray(prob)
    edges = np.linspace(0, 1, n_bins + 1)
    bins, ece = [], 0.0
    for i in range(n_bins):
        m = (prob >= edges[i]) & (prob < edges[i + 1] if i < n_bins - 1 else prob <= edges[i + 1])
        if m.sum():
            conf, acc = float(prob[m].mean()), float(y[m].mean())
            ece += m.mean() * abs(conf - acc)
            bins.append({"bin": f"{edges[i]:.1f}-{edges[i+1]:.1f}", "count": int(m.sum()),
                         "mean_predicted": conf, "observed_phishing_rate": acc})
    corr = float(np.corrcoef([b["mean_predicted"] for b in bins],
                             [b["observed_phishing_rate"] for b in bins])[0, 1]) if len(bins) > 2 else None
    return {"bins": bins, "expected_calibration_error": float(ece),
            "brier_score": float(brier_score_loss(y, prob)), "pearson_r_bins": corr}
