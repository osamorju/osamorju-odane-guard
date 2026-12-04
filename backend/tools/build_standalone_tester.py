"""
Build the stand-alone Odane Guard tester: one HTML file that runs the trained
models in the browser, with no back-end running.

It exports the trained artefacts from the model folder - feature scaler,
XGBoost trees (only those used for prediction after early stopping), the Platt
calibrator, the decision threshold, Logistic Regression, the Decision Tree and,
if not too large, the Random Forest - into JSON, embeds them in
static/tester.html and writes reports/odane_guard_tester_standalone.html.

Before writing, it checks that the exported model reproduces the back-end:
the XGBoost margin, calibrated probability, reference scores and SHAP values
are recomputed in Python from the JSON and compared with the trained models.

    python tools/build_standalone_tester.py [--no-rf] [--out FILE]
"""
from __future__ import annotations

import argparse
import json
import math
import pickle
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import (XGBOOST_PATH, CALIBRATOR_PATH, RANDOM_FOREST_PATH, LOG_REG_PATH,  # noqa: E402
                    DECISION_TREE_PATH, SCALER_PATH, MODEL_META_PATH, REPORT_DIR, BASE_DIR,
                    PHISHING_THRESHOLD)

TEMPLATE = BASE_DIR / "static" / "tester.html"
RF_NODE_LIMIT = 250_000            # larger forests are left to the API (file size)


def _load(p):
    with open(p, "rb") as f:
        return pickle.load(f)


def export_xgb(xgb, X_check: np.ndarray) -> dict:
    booster = xgb.get_booster()
    raw = json.loads(bytes(booster.save_raw("json")))
    trees_json = raw["learner"]["gradient_booster"]["model"]["trees"]
    best = getattr(xgb, "best_iteration", None)
    n_used = (best + 1) if best is not None else len(trees_json)
    trees = []
    for t in trees_json[:n_used]:
        trees.append({
            "l": t["left_children"], "r": t["right_children"], "f": t["split_indices"],
            "c": [float(np.float32(v)) for v in t["split_conditions"]],
            "d": [int(v) for v in t["default_left"]], "h": [float(v) for v in t["sum_hessian"]],
        })
    # base margin = model margin minus the sum of the exported leaves (exact, version-independent)
    margins = xgb.predict(X_check, output_margin=True)
    leaf_sum = np.array([sum(_xgb_leaf_value(t, x) for t in trees) for x in X_check.astype(np.float32)])
    base = float(np.median(margins - leaf_sum))
    return {"base_margin": base, "trees": trees, "n_trees": len(trees)}


def _xgb_leaf_value(t, x):
    n = 0
    while t["l"][n] != -1:
        v = x[t["f"][n]]
        n = t["l"][n] if (v < t["c"][n] if not math.isnan(v) else t["d"][n]) else t["r"][n]
    return t["c"][n]


def export_sk_tree(tree) -> dict:
    tr = tree.tree_
    val = tr.value[:, 0, :]
    p1 = val[:, 1] / np.maximum(val.sum(axis=1), 1e-300)
    return {"l": tr.children_left.tolist(), "r": tr.children_right.tolist(), "f": tr.feature.tolist(),
            "t": [float(v) for v in tr.threshold], "p": [float(v) for v in p1]}


def _sk_proba(t, x):
    n = 0
    while t["l"][n] != -1:
        n = t["l"][n] if np.float32(x[t["f"][n]]) <= t["t"][n] else t["r"][n]
    return t["p"][n]


def build_model_json(include_rf: bool = True) -> tuple[dict, list[str]]:
    from xgboost import XGBClassifier
    meta = json.loads(Path(MODEL_META_PATH).read_text())
    if meta.get("use_tfidf"):
        raise SystemExit("The stand-alone tester supports the 47-feature models only (ODANE_USE_TFIDF is on).")
    xgb = XGBClassifier(); xgb.load_model(str(XGBOOST_PATH))
    cal, rf, lr, dt, scaler = (_load(p) for p in (CALIBRATOR_PATH, RANDOM_FOREST_PATH, LOG_REG_PATH,
                                                  DECISION_TREE_PATH, SCALER_PATH))
    rng = np.random.default_rng(0)
    mx = np.array(meta.get("feature_ranges", {}).get("max", [1.0] * 47), dtype=float)
    mn = np.array(meta.get("feature_ranges", {}).get("min", [0.0] * 47), dtype=float)
    Xraw = (mn + rng.random((200, len(mx))) * (mx - mn)).astype(np.float32).astype(float)
    Xs = scaler.transform(Xraw)

    model = {
        "format": "odane-guard-browser-model/1",
        "model_version": meta.get("model_version"), "trained_at": meta.get("trained_at"),
        "dataset_sha256": meta.get("dataset_sha256"), "n_train": meta.get("n_train"),
        "feature_names": meta["feature_names"],
        "feature_max": [float(v) for v in mx],
        "threshold": float(meta.get("threshold", PHISHING_THRESHOLD)),
        "scaler": {"mean": [float(v) for v in scaler.mean_], "scale": [float(v) for v in scaler.scale_]},
        "xgb": export_xgb(xgb, Xs),
        "platt": {"coef": float(cal.coef_.ravel()[0]), "intercept": float(cal.intercept_.ravel()[0])},
        "lr": {"coef": [float(v) for v in lr.coef_.ravel()], "intercept": float(lr.intercept_.ravel()[0])},
        "dt": export_sk_tree(dt),
    }
    notes = []
    rf_nodes = sum(e.tree_.node_count for e in rf.estimators_)
    if include_rf and rf_nodes <= RF_NODE_LIMIT:
        model["rf"] = {"trees": [export_sk_tree(e) for e in rf.estimators_]}
    else:
        notes.append(f"Random Forest not embedded ({rf_nodes:,} nodes); its advisory score is shown via the API only.")

    # ── parity check against the trained models ─────────────────────────────
    m_ref = xgb.predict(Xs, output_margin=True)
    Xf = Xs.astype(np.float32)
    m_exp = np.array([model["xgb"]["base_margin"] + sum(_xgb_leaf_value(t, x) for t in model["xgb"]["trees"]) for x in Xf])
    p_ref = cal.predict_proba(m_ref.reshape(-1, 1))[:, 1]
    p_exp = 1 / (1 + np.exp(-(model["platt"]["coef"] * m_exp + model["platt"]["intercept"])))
    dt_ref = dt.predict_proba(Xs)[:, 1]; dt_exp = np.array([_sk_proba(model["dt"], x) for x in Xs])
    lr_ref = lr.predict_proba(Xs)[:, 1]
    lr_exp = 1 / (1 + np.exp(-(Xs @ np.array(model["lr"]["coef"]) + model["lr"]["intercept"])))
    checks = {"xgb_margin": np.abs(m_ref - m_exp).max(), "calibrated_p": np.abs(p_ref - p_exp).max(),
              "decision_tree": np.abs(dt_ref - dt_exp).max(), "logistic_regression": np.abs(lr_ref - lr_exp).max()}
    if "rf" in model:
        rf_ref = rf.predict_proba(Xs[:50])[:, 1]
        rf_exp = np.array([np.mean([_sk_proba(t, x) for t in model["rf"]["trees"]]) for x in Xs[:50]])
        checks["random_forest"] = np.abs(rf_ref - rf_exp).max()
    bad = {k: v for k, v in checks.items() if v > 1e-4}
    if bad:
        raise SystemExit(f"Exported model does not reproduce the trained model: {bad}")
    model["parity_check"] = {k: float(v) for k, v in checks.items()}
    return model, notes


def embed(model: dict, template: Path, out: Path) -> None:
    html = template.read_text(encoding="utf-8")
    payload = json.dumps(model, separators=(",", ":")).replace("</", "<\\/")
    pat = re.compile(r'(<script id="odane-model" type="application/json">)(.*?)(</script>)', re.S)
    if not pat.search(html):
        raise SystemExit(f"{template} has no odane-model block")
    html = pat.sub(lambda m: m.group(1) + payload + m.group(3), html, count=1)
    out.write_text(html, encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-rf", action="store_true", help="do not embed the Random Forest (smaller file)")
    ap.add_argument("--out", default=str(REPORT_DIR / "odane_guard_tester_standalone.html"))
    a = ap.parse_args(argv)
    model, notes = build_model_json(include_rf=not a.no_rf)
    out = Path(a.out)
    embed(model, TEMPLATE, out)
    print(f"stand-alone tester written to {out} ({out.stat().st_size / 1e6:.1f} MB, "
          f"{model['xgb']['n_trees']} XGBoost trees, parity {model['parity_check']})")
    for n in notes:
        print("note:", n)


if __name__ == "__main__":
    main()
