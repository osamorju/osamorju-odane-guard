"""
Odane Guard - Model Training and Evaluation Pipeline (thesis Chapters 3 and 4)

  1. Extract the 47 engineered features (Table 3.1) from every email
  2. Stratified 80 / 15 / 5 split into training, validation and test sets (Table 4.1)
  3. Standardise features (fitted on the training set only)
  4. Optional Bayesian hyperparameter search (5-fold, 100 iterations; Section 3.3.4.2);
     otherwise the final hyperparameters reported in Chapter 4 are used
  5. 10-fold stratified cross-validation on the training set (Section 3.3.4.3)
  6. Fit Decision Tree, Logistic Regression, Random Forest and XGBoost
     (XGBoost with early stopping on the validation set, patience 20)
  7. Platt-scale the XGBoost output on the validation set (Section 5.2.2)
  8. Evaluate every model on the held-out test set and write all Chapter 4
     statistics to reports/evaluation_report.json, plus the CSV files used to
     draw the Chapter 4 figures

Run through train.py:  python train.py --dataset data/emails.csv [--tune]
"""

from __future__ import annotations

import hashlib
import json
import logging
import pickle
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import (
    XGBOOST_PARAMS, XGB_EARLY_STOPPING_ROUNDS, RF_PARAMS, LR_PARAMS, DT_PARAMS,
    SEARCH_SPACES, BAYES_ITERATIONS, BAYES_CV_FOLDS,
    XGBOOST_PATH, CALIBRATOR_PATH, RANDOM_FOREST_PATH, LOG_REG_PATH, DECISION_TREE_PATH,
    SCALER_PATH, VECTORISER_PATH, MODEL_META_PATH, MODEL_DIR, REPORT_DIR,
    USE_TFIDF, TFIDF_MAX_FEATURES, TFIDF_NGRAM_RANGE,
    TRAIN_SPLIT, VALIDATION_SPLIT, TEST_SPLIT, CV_FOLDS, BOOTSTRAP_ITERS, RANDOM_STATE,
    PHISHING_THRESHOLD, MODEL_VERSION,
)
from models.feature_extractor import EmailFeatureExtractor
from models import evaluation as ev

log = logging.getLogger("odane_guard.trainer")

MODEL_ORDER = ["decision_tree", "logistic_regression", "random_forest", "xgboost"]
MODEL_LABELS = {"decision_tree": "Decision Tree", "logistic_regression": "Logistic Regression",
                "random_forest": "Random Forest", "xgboost": "XGBoost"}
FEATURE_GROUPS = {"Header-based": range(0, 12), "Content-based": range(12, 23),
                  "URL-based": range(23, 37), "Linguistic": range(37, 47)}


class OdaneGuardTrainer:

    def __init__(self, tune: bool = False):
        self.tune = tune
        self.extractor = EmailFeatureExtractor()
        self.scaler = StandardScaler()
        self.vectoriser = (TfidfVectorizer(max_features=TFIDF_MAX_FEATURES, ngram_range=TFIDF_NGRAM_RANGE,
                                           sublinear_tf=True, strip_accents="unicode", stop_words="english")
                           if USE_TFIDF else None)
        self.models = {
            "decision_tree": DecisionTreeClassifier(**DT_PARAMS),
            "logistic_regression": LogisticRegression(**LR_PARAMS),
            "random_forest": RandomForestClassifier(**RF_PARAMS),
            "xgboost": XGBClassifier(**XGBOOST_PARAMS, early_stopping_rounds=XGB_EARLY_STOPPING_ROUNDS),
        }
        self.calibrator = None
        self.report: dict = {}
        self.feature_names: list[str] = []

    # ------------------------------------------------------------------ data
    def load_dataset(self, csv_path: str) -> None:
        df = pd.read_csv(csv_path)
        if "label" not in df.columns:
            raise ValueError("CSV needs a 'label' column (1/phishing, 0/legitimate).")
        if "raw_email" in df.columns:
            raws = df["raw_email"].fillna("").astype(str).tolist()
        elif {"subject", "body"} <= set(df.columns):
            snd = df["sender"].fillna("") if "sender" in df.columns else pd.Series([""] * len(df))
            raws = [f"From: {s}\nSubject: {sub}\n\n{b}" for s, sub, b in
                    zip(snd, df["subject"].fillna(""), df["body"].fillna(""))]
        else:
            raise ValueError("CSV must contain 'raw_email' or 'subject' and 'body' columns.")
        y = df["label"].map(lambda v: 1 if str(v).strip().lower() in ("1", "phishing", "phish", "spam") else 0).to_numpy()
        self.dataset_sha256 = hashlib.sha256(Path(csv_path).read_bytes()).hexdigest()

        log.info(f"Extracting 47 features from {len(raws):,} emails ...")
        t0 = time.perf_counter()
        X47, names = [], None
        for r in raws:
            v, names = self.extractor.extract(r)
            X47.append(v)
        X47 = np.vstack(X47).astype(float)
        self.feature_names = names
        self.feature_extraction_ms = (time.perf_counter() - t0) * 1000 / max(1, len(raws))

        idx = np.arange(len(y))
        i_trval, i_test = train_test_split(idx, test_size=TEST_SPLIT, stratify=y, random_state=RANDOM_STATE)
        val_ratio = VALIDATION_SPLIT / (TRAIN_SPLIT + VALIDATION_SPLIT)
        i_train, i_val = train_test_split(i_trval, test_size=val_ratio, stratify=y[i_trval], random_state=RANDOM_STATE)
        self.idx = {"train": i_train, "val": i_val, "test": i_test}
        self.X47, self.y, self.raws = X47, y, raws

        X = X47
        if self.vectoriser is not None:
            self.vectoriser.fit([raws[i] for i in i_train])
            X = np.hstack([X47, self.vectoriser.transform(raws).toarray()])
        self.scaler.fit(X[i_train])
        Xs = self.scaler.transform(X)
        self.X_train, self.y_train = Xs[i_train], y[i_train]
        self.X_val, self.y_val = Xs[i_val], y[i_val]
        self.X_test, self.y_test = Xs[i_test], y[i_test]

        comp = {}
        for part, ii in self.idx.items():
            comp[part] = {"legitimate": int((y[ii] == 0).sum()), "phishing": int((y[ii] == 1).sum()), "total": int(len(ii))}
        self.report["dataset"] = {"path": str(csv_path), "sha256": self.dataset_sha256, "n_emails": int(len(y)),
                                  "composition": comp, "use_tfidf": USE_TFIDF,
                                  "n_model_inputs": int(X.shape[1]),
                                  "feature_extraction_ms_per_email": round(self.feature_extraction_ms, 3)}
        log.info(f"Split - train {len(i_train):,} | validation {len(i_val):,} | test {len(i_test):,}")

    # ------------------------------------------------------------------ tuning
    def _bayes_tune(self) -> None:
        try:
            from skopt import BayesSearchCV
            from skopt.space import Real, Integer
        except ImportError:
            log.warning("scikit-optimize not installed; using the Chapter 4 hyperparameters.")
            return
        cv = StratifiedKFold(n_splits=BAYES_CV_FOLDS, shuffle=True, random_state=RANDOM_STATE)
        self.report["tuning"] = {}
        for name, space in SEARCH_SPACES.items():
            dims = {}
            for k, v in space.items():
                if len(v) == 3:
                    dims[k] = Real(v[0], v[1], prior="log-uniform")
                elif isinstance(v[0], int) and isinstance(v[1], int):
                    dims[k] = Integer(*v)
                else:
                    dims[k] = Real(*v)
            base = self.models[name]
            if name == "xgboost":
                base = XGBClassifier(**XGBOOST_PARAMS)
            log.info(f"Bayesian search for {name} ({BAYES_ITERATIONS} iterations) ...")
            bs = BayesSearchCV(base, dims, n_iter=BAYES_ITERATIONS, cv=cv, scoring="f1",
                               random_state=RANDOM_STATE, n_jobs=-1)
            bs.fit(self.X_train, self.y_train)
            params = {k: (v.item() if hasattr(v, "item") else v) for k, v in bs.best_params_.items()}
            self.report["tuning"][name] = {"best_params": params, "best_cv_f1": float(bs.best_score_)}
            self.models[name].set_params(**params)

    # ------------------------------------------------------------------ training
    def train_all(self) -> dict:
        if self.tune:
            self._bayes_tune()
        skf = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_STATE)
        self.results = {}
        for name in MODEL_ORDER:
            model = self.models[name]
            log.info(f"{CV_FOLDS}-fold cross-validation: {name} ...")
            cv_model = XGBClassifier(**XGBOOST_PARAMS) if name == "xgboost" else model
            cv = cross_validate(cv_model, self.X_train, self.y_train, cv=skf,
                                scoring=["accuracy", "f1", "roc_auc"], return_train_score=True, n_jobs=1)
            log.info(f"Fitting {name} ...")
            t0 = time.perf_counter()
            if name == "xgboost":
                model.fit(self.X_train, self.y_train, eval_set=[(self.X_val, self.y_val)], verbose=False)
            else:
                model.fit(self.X_train, self.y_train)
            train_s = time.perf_counter() - t0
            accs = cv["test_accuracy"]
            self.results[name] = {
                "cv_folds": [float(a) for a in accs],
                "cv": {"mean_accuracy": float(accs.mean()), "std": float(accs.std(ddof=1)),
                       "min_fold": float(accs.min()), "max_fold": float(accs.max()),
                       "ci95_half_width": float(1.96 * accs.std(ddof=1) / np.sqrt(len(accs))),
                       "mean_f1": float(cv["test_f1"].mean()), "mean_auc": float(cv["test_roc_auc"].mean())},
                "training_time_s": round(train_s, 3),
            }
        # Platt scaling of XGBoost on the validation set (Section 5.2.2)
        margin_val = self.models["xgboost"].predict(self.X_val, output_margin=True).reshape(-1, 1)
        self.calibrator = LogisticRegression(C=1e6, solver="lbfgs").fit(margin_val, self.y_val)
        self._evaluate()
        return self.report

    def calibrated_xgb(self, X) -> np.ndarray:
        m = self.models["xgboost"].predict(X, output_margin=True).reshape(-1, 1)
        return self.calibrator.predict_proba(m)[:, 1]

    # ------------------------------------------------------------------ evaluation
    def _timing(self, model, X) -> dict:
        t0 = time.perf_counter(); model.predict_proba(X); batch = (time.perf_counter() - t0) * 1000 / len(X)
        n = min(300, len(X)); t0 = time.perf_counter()
        for i in range(n):
            model.predict_proba(X[i:i + 1])
        single = (time.perf_counter() - t0) * 1000 / n
        return {"prediction_ms_per_email_batch": round(batch, 4), "prediction_ms_per_email_single": round(single, 4),
                "throughput_emails_per_s_single": round(1000 / single, 1) if single else None}

    def _evaluate(self) -> None:
        y = self.y_test
        scores, preds = {}, {}
        models_out = {}
        for name in MODEL_ORDER:
            m = self.models[name]
            p = m.predict_proba(self.X_test)[:, 1]
            scores[name], preds[name] = p, (p >= 0.5).astype(int)
            r = self.results[name]
            r["train_accuracy"] = float((m.predict(self.X_train) == self.y_train).mean())
            r["validation_accuracy"] = float((m.predict(self.X_val) == self.y_val).mean())
            r["test"] = ev.per_class_metrics(y, preds[name], p)
            r["error_rates"] = ev.error_rates(y, preds[name])
            r["accuracy_ci"] = ev.bootstrap_accuracy_ci(y, preds[name], BOOTSTRAP_ITERS)
            r["auc_delong"] = ev.delong_auc_ci(y, p)
            r["youden_threshold"] = ev.youden_threshold(y, p)
            r["timing"] = self._timing(m, self.X_test)
            if name == "random_forest" and hasattr(m, "oob_score_"):
                r["oob_error"] = float(1 - m.oob_score_)
            if name == "xgboost":
                r["best_iteration"] = int(getattr(m, "best_iteration", XGBOOST_PARAMS["n_estimators"]))
            models_out[name] = r
        # pairwise statistics
        pair = {"mcnemar": {}, "delong": {}, "cohens_h_vs_xgboost": {}}
        for a in MODEL_ORDER:
            for b in MODEL_ORDER:
                if a < b:
                    key = f"{a}__vs__{b}"
                    pair["mcnemar"][key] = ev.mcnemar(y, preds[a], preds[b])
                    pair["delong"][key] = ev.delong_test(y, scores[a], scores[b])
        xa = models_out["xgboost"]["test"]["overall"]["accuracy"]
        for name in MODEL_ORDER[:-1]:
            pair["cohens_h_vs_xgboost"][name] = ev.cohens_h(xa, models_out[name]["test"]["overall"]["accuracy"])
        # deployed configuration: Platt-calibrated XGBoost at threshold 0.52
        pc = self.calibrated_xgb(self.X_test)
        dep_pred = (pc >= PHISHING_THRESHOLD).astype(int)
        deployed = {"threshold": PHISHING_THRESHOLD,
                    "test": ev.per_class_metrics(y, dep_pred, pc),
                    "error_rates": ev.error_rates(y, dep_pred),
                    "confidence_tiers": ev.confidence_tiers(y, pc, PHISHING_THRESHOLD),
                    "calibration": ev.calibration(y, pc),
                    "calibration_uncalibrated": ev.calibration(y, scores["xgboost"])}
        self.report.update({"models": models_out, "pairwise": pair, "deployed_xgboost": deployed})
        self._feature_analysis()
        self._global_shap()
        self._write_csvs(scores, pc)

    def _feature_analysis(self) -> None:
        Xtr = self.X47[self.idx["train"]]; ytr = self.y[self.idx["train"]]
        ks = []
        for j, f in enumerate(self.feature_names):
            a, b = Xtr[ytr == 0, j], Xtr[ytr == 1, j]
            r = ks_2samp(a, b) if len(a) and len(b) else None
            ks.append({"feature": f, "D": float(r.statistic) if r else None, "p_value": float(r.pvalue) if r else None})
        ks.sort(key=lambda d: -(d["D"] or 0))
        C = np.corrcoef(Xtr, rowvar=False)
        summ = []
        for g, rng in FEATURE_GROUPS.items():
            ii = list(rng); other = [k for k in range(47) if k not in ii]
            w = [abs(C[i, j]) for i in ii for j in ii if i < j and not np.isnan(C[i, j])]
            x = [abs(C[i, j]) for i in ii for j in other if not np.isnan(C[i, j])]
            summ.append({"category": g, "n_features": len(ii),
                         "internal_range": [float(min(w)), float(max(w))] if w else None,
                         "cross_range": [float(min(x)), float(max(x))] if x else None})
        self.report["features"] = {"names": self.feature_names, "ks": ks, "correlation_summary": summ}
        pd.DataFrame(C, index=self.feature_names, columns=self.feature_names).round(4).to_csv(REPORT_DIR / "tableD1_correlation.csv")

    def _global_shap(self) -> None:
        try:
            import shap
            expl = shap.TreeExplainer(self.models["xgboost"])
            sv = expl.shap_values(self.X_test)
            sv = sv[:, :47]
            imp = np.abs(sv).mean(axis=0)
            order = np.argsort(-imp)
            self.report["global_shap"] = [{"rank": int(k + 1), "feature": self.feature_names[i],
                                           "mean_abs_shap": float(imp[i])} for k, i in enumerate(order)]
        except Exception as e:
            log.warning(f"Global SHAP not computed: {e}")
            self.report["global_shap"] = []

    def _write_csvs(self, scores: dict, pc: np.ndarray) -> None:
        tr = self.idx["train"]
        df = pd.DataFrame(self.X47[tr], columns=self.feature_names)
        df["label"] = self.y[tr]
        df.to_csv(REPORT_DIR / "features_47_train.csv", index=False)
        pd.DataFrame({"y_true": self.y_test, "p_dt": scores["decision_tree"], "p_lr": scores["logistic_regression"],
                      "p_rf": scores["random_forest"], "p_xgb": scores["xgboost"],
                      "p_xgb_calibrated": pc}).to_csv(REPORT_DIR / "test_scores.csv", index=False)

    # ------------------------------------------------------------------ persistence
    def save_models(self) -> None:
        self.models["xgboost"].save_model(str(XGBOOST_PATH))     # native binary format
        for name, path in (("random_forest", RANDOM_FOREST_PATH), ("logistic_regression", LOG_REG_PATH),
                           ("decision_tree", DECISION_TREE_PATH)):
            with open(path, "wb") as f:
                pickle.dump(self.models[name], f)
        with open(CALIBRATOR_PATH, "wb") as f:
            pickle.dump(self.calibrator, f)
        with open(SCALER_PATH, "wb") as f:
            pickle.dump(self.scaler, f)
        if self.vectoriser is not None:
            with open(VECTORISER_PATH, "wb") as f:
                pickle.dump(self.vectoriser, f)
        sizes = {}
        for name, path in (("xgboost", XGBOOST_PATH), ("random_forest", RANDOM_FOREST_PATH),
                           ("logistic_regression", LOG_REG_PATH), ("decision_tree", DECISION_TREE_PATH)):
            sizes[name] = round(Path(path).stat().st_size / 1e6, 3)
            if "models" in self.report:
                self.report["models"][name]["model_size_mb"] = sizes[name]
        meta = {"model_version": MODEL_VERSION, "trained_at": datetime.now(timezone.utc).isoformat(),
                "feature_names": self.feature_names, "use_tfidf": USE_TFIDF,
                "threshold": PHISHING_THRESHOLD, "dataset_sha256": self.dataset_sha256,
                "n_train": int(len(self.idx["train"])),
                "feature_ranges": {"min": self.X47[self.idx["train"]].min(axis=0).tolist(),
                                   "max": self.X47[self.idx["train"]].max(axis=0).tolist()}}
        MODEL_META_PATH.write_text(json.dumps(meta, indent=2))
        (REPORT_DIR / "evaluation_report.json").write_text(json.dumps(self.report, indent=2, default=float))
        log.info(f"Models saved to {MODEL_DIR}; report saved to {REPORT_DIR}")
