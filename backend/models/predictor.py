"""
Odane Guard - Real-time Decision Engine (thesis Sections 3.3.6, 5.1.1 and 5.2)

For every email:
  1. Extract the 47 engineered features (Table 3.1) and validate them
  2. Standardise with the training-set scaler
  3. XGBoost (the sole decision model) -> Platt-calibrated phishing probability
  4. Decision threshold 0.52, confidence tier, recommended action, severity
  5. SHAP TreeExplainer: per-feature contributions for this email
  6. Advisory reference scores from Random Forest, Logistic Regression and
     Decision Tree, reported for analysts and drift monitoring only.
     They never change the verdict.

Production details from Section 5.2.1: XGBoost loaded from its native binary
file, warm-up predictions at start-up, and an LRU cache (10,000 entries)
keyed by a hash of the normalised email so that repeated campaign emails
skip recomputation.
"""

from __future__ import annotations

import hashlib
import json
import logging
import pickle
import time
from collections import OrderedDict
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional

import numpy as np

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import (
    PHISHING_THRESHOLD, CONF_HIGH, CONF_MEDIUM, QUARANTINE_THRESH, SEVERITY_LEVELS,
    XGBOOST_PATH, CALIBRATOR_PATH, RANDOM_FOREST_PATH, LOG_REG_PATH, DECISION_TREE_PATH,
    SCALER_PATH, VECTORISER_PATH, MODEL_META_PATH, MODEL_VERSION,
    FEATURE_CACHE_SIZE, WARMUP_REQUESTS, XGBOOST_PARAMS,
)
from models.feature_extractor import EmailFeatureExtractor

log = logging.getLogger("odane_guard.predictor")

REFERENCE_MODELS = ("random_forest", "logistic_regression", "decision_tree")


@dataclass
class ClassificationResult:
    label: str                 # PHISHING | LEGITIMATE (from XGBoost only)
    phishing_prob: float       # Platt-calibrated XGBoost probability
    threshold: float
    confidence: str            # HIGH | MEDIUM | LOW (Section 5.2.2)
    severity: str              # CRITICAL | HIGH | MEDIUM | LOW | INFORMATIONAL
    action: str                # BLOCK | QUARANTINE | REVIEW | ALLOW
    xgboost_score: float       # calibrated (same as phishing_prob)
    xgboost_raw_score: float   # uncalibrated XGBoost output
    reference_scores: dict     # advisory only
    reference_mean: float      # mean of the four model scores, advisory only
    models_agreeing: int
    top_features: list = field(default_factory=list)
    shap_values: dict = field(default_factory=dict)
    shap_base_value: float = 0.0
    feature_vector: list = field(default_factory=list)
    feature_names: list = field(default_factory=list)
    input_warnings: list = field(default_factory=list)
    feature_ms: float = 0.0
    model_ms: float = 0.0
    inference_time_ms: float = 0.0
    cache_hit: bool = False
    model_version: str = MODEL_VERSION
    feature_checksum: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


class _LRU:
    def __init__(self, size: int):
        self.size, self.d = size, OrderedDict()
        self.hits = self.misses = 0

    def get(self, k):
        if k in self.d:
            self.d.move_to_end(k); self.hits += 1
            return self.d[k]
        self.misses += 1
        return None

    def put(self, k, v):
        self.d[k] = v; self.d.move_to_end(k)
        if len(self.d) > self.size:
            self.d.popitem(last=False)


class OdaneGuardPredictor:

    def __init__(self, xgb_model, calibrator, rf, lr, dt, scaler, vectoriser=None, meta: Optional[dict] = None):
        self.xgb, self.calibrator = xgb_model, calibrator
        self.reference = {"random_forest": rf, "logistic_regression": lr, "decision_tree": dt}
        self.scaler, self.vectoriser = scaler, vectoriser
        self.meta = meta or {}
        self.extractor = EmailFeatureExtractor()
        self.cache = _LRU(FEATURE_CACHE_SIZE)
        rng = self.meta.get("feature_ranges")
        self._min = np.array(rng["min"]) if rng else None
        self._max = np.array(rng["max"]) if rng else None
        try:
            import shap
            self._explainer = shap.TreeExplainer(self.xgb)
        except Exception as e:
            self._explainer = None
            log.warning(f"SHAP explainer unavailable: {e}")
        self._warm_up()

    @property
    def models(self) -> dict:
        return {"xgboost": self.xgb, **self.reference}

    @classmethod
    def from_disk(cls) -> "OdaneGuardPredictor":
        from xgboost import XGBClassifier
        def _load(p):
            with open(p, "rb") as f:
                return pickle.load(f)
        if not Path(XGBOOST_PATH).exists():
            raise FileNotFoundError(XGBOOST_PATH)
        t0 = time.perf_counter()
        xgb = XGBClassifier(n_jobs=XGBOOST_PARAMS["n_jobs"])
        xgb.load_model(str(XGBOOST_PATH))
        log.info(f"XGBoost loaded from native binary in {(time.perf_counter() - t0):.2f}s")
        meta = json.loads(Path(MODEL_META_PATH).read_text()) if Path(MODEL_META_PATH).exists() else {}
        vec = _load(VECTORISER_PATH) if meta.get("use_tfidf") and Path(VECTORISER_PATH).exists() else None
        rf = _load(RANDOM_FOREST_PATH)
        # One email is scored at a time: a per-call thread pool (n_jobs=-1, used for training)
        # costs far more than the 200 tree look-ups, so the advisory forest runs single-threaded.
        if hasattr(rf, "n_jobs"):
            rf.set_params(n_jobs=1)
        return cls(xgb, _load(CALIBRATOR_PATH), rf, _load(LOG_REG_PATH),
                   _load(DECISION_TREE_PATH), _load(SCALER_PATH), vec, meta)

    # ------------------------------------------------------------------ helpers
    def _warm_up(self) -> None:
        sample = "From: warmup@example.com\nSubject: warm-up\n\nThis is a warm-up message."
        for _ in range(WARMUP_REQUESTS):
            self.predict(sample, use_cache=False)
        self.cache = _LRU(FEATURE_CACHE_SIZE)
        log.info("Warm-up complete.")

    def _validate(self, x: np.ndarray, names: list[str]) -> list[str]:
        warn = []
        if not np.all(np.isfinite(x)):
            warn.append("non-finite feature values replaced by 0")
        if np.any(x < 0):
            warn.append("negative feature values detected: " + ", ".join(n for n, v in zip(names, x) if v < 0))
        if self._max is not None:
            far = [n for n, v, mx in zip(names, x, self._max) if mx > 0 and v > 10 * mx]
            if far:
                warn.append("values far outside the training range: " + ", ".join(far[:5]))
        return warn

    @staticmethod
    def _confidence(p: float, threshold: float) -> str:
        c = p if p >= threshold else 1 - p
        return "HIGH" if c > CONF_HIGH else "MEDIUM" if c >= CONF_MEDIUM else "LOW"

    @staticmethod
    def _action(p: float, threshold: float) -> str:
        if p >= CONF_HIGH:
            return "BLOCK"
        if p >= QUARANTINE_THRESH:
            return "QUARANTINE"
        if p >= threshold:
            return "REVIEW"
        return "ALLOW"

    @staticmethod
    def _severity(p: float) -> str:
        for name, lo in SEVERITY_LEVELS:
            if p >= lo:
                return name
        return "INFORMATIONAL"

    # ------------------------------------------------------------------ predict
    def predict(self, raw_email: str, include_shap: bool = True, use_cache: bool = True) -> ClassificationResult:
        t0 = time.perf_counter()
        key = hashlib.sha256(" ".join(raw_email.split()).lower().encode("utf-8", "ignore")).hexdigest()
        if use_cache:
            hit = self.cache.get(key)
            if hit is not None:
                r = ClassificationResult(**{**hit.to_dict(), "cache_hit": True,
                                            "inference_time_ms": round((time.perf_counter() - t0) * 1000, 3)})
                return r

        feats, names = self.extractor.extract(raw_email)
        x = np.nan_to_num(np.asarray(feats, dtype=float), nan=0.0, posinf=0.0, neginf=0.0)
        warnings = self._validate(np.asarray(feats, dtype=float), names)
        X = x.reshape(1, -1)
        if self.vectoriser is not None:
            body = self.extractor._get_body(self.extractor._parse_email(raw_email))
            X = np.hstack([X, self.vectoriser.transform([body]).toarray()])
        Xs = self.scaler.transform(X)
        t1 = time.perf_counter()

        margin = float(self.xgb.predict(Xs, output_margin=True)[0])
        raw_p = float(1 / (1 + np.exp(-margin)))
        p = float(self.calibrator.predict_proba(np.array([[margin]]))[0, 1])
        t2 = time.perf_counter()

        ref = {n: round(float(m.predict_proba(Xs)[0, 1]), 4) for n, m in self.reference.items()}
        label = "PHISHING" if p >= self.threshold else "LEGITIMATE"
        agree = 1 + sum(1 for v in ref.values() if (v >= 0.5) == (label == "PHISHING"))

        top, shap_dict, base = [], {}, 0.0
        if include_shap and self._explainer is not None:
            try:
                sv = self._explainer.shap_values(Xs)
                sv = np.asarray(sv[1] if isinstance(sv, list) else sv)[0][:len(names)]
                base = float(np.ravel(self._explainer.expected_value)[0])
                shap_dict = {n: round(float(v), 6) for n, v in zip(names, sv)}
                order = sorted(range(len(names)), key=lambda i: -abs(sv[i]))[:8]
                top = [{"feature": names[i], "shap_value": round(float(sv[i]), 6),
                        "direction": "phishing" if sv[i] > 0 else "legitimate",
                        "raw_value": round(float(x[i]), 4)} for i in order]
            except Exception as e:
                log.warning(f"SHAP failed: {e}")

        t3 = time.perf_counter()
        res = ClassificationResult(
            label=label, phishing_prob=round(p, 4), threshold=self.threshold,
            confidence=self._confidence(p, self.threshold), severity=self._severity(p),
            action=self._action(p, self.threshold),
            xgboost_score=round(p, 4), xgboost_raw_score=round(raw_p, 4),
            reference_scores=ref,
            reference_mean=round(float(np.mean([raw_p, *ref.values()])), 4),
            models_agreeing=agree, top_features=top, shap_values=shap_dict, shap_base_value=base,
            feature_vector=[round(float(v), 4) for v in x], feature_names=names,
            input_warnings=warnings,
            feature_ms=round((t1 - t0) * 1000, 3), model_ms=round((t2 - t1) * 1000, 3),
            inference_time_ms=round((t3 - t0) * 1000, 3),
            feature_checksum=hashlib.sha256(np.asarray(x, dtype=np.float32).tobytes()).hexdigest()[:16],
        )
        if use_cache:
            self.cache.put(key, res)
        return res

    @property
    def threshold(self) -> float:
        return float(self.meta.get("threshold", PHISHING_THRESHOLD))

    def predict_batch(self, raw_emails: list[str], include_shap: bool = False) -> list[ClassificationResult]:
        return [self.predict(e, include_shap=include_shap) for e in raw_emails]
