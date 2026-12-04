"""
Odane Guard - Configuration
Real-time Phishing Email Detection System
Author: Jude Osamor | Glasgow Caledonian University PhD

Every value below is taken from the thesis; the section that specifies it is
given beside each block so that code and thesis can be checked against each other.
"""

import os
from pathlib import Path

# -- Paths --------------------------------------------------------------------
BASE_DIR    = Path(__file__).parent
MODEL_DIR   = Path(os.getenv("ODANE_MODEL_DIR", BASE_DIR / "models" / "saved"))
DATA_DIR    = BASE_DIR / "data"
LOG_DIR     = BASE_DIR / "logs"
REPORT_DIR  = Path(os.getenv("ODANE_REPORT_DIR", BASE_DIR / "reports"))
for d in (MODEL_DIR, DATA_DIR, LOG_DIR, REPORT_DIR):
    d.mkdir(parents=True, exist_ok=True)

# -- Model files (Section 5.2.1: XGBoost stored in its native binary format,
#    not pickle, to reduce loading time) ---------------------------------------
XGBOOST_PATH       = MODEL_DIR / "xgboost_model.ubj"
CALIBRATOR_PATH    = MODEL_DIR / "xgboost_platt.pkl"
RANDOM_FOREST_PATH = MODEL_DIR / "random_forest_model.pkl"
LOG_REG_PATH       = MODEL_DIR / "logistic_regression_model.pkl"
DECISION_TREE_PATH = MODEL_DIR / "decision_tree_model.pkl"
SCALER_PATH        = MODEL_DIR / "feature_scaler.pkl"
VECTORISER_PATH    = MODEL_DIR / "tfidf_vectoriser.pkl"     # only if USE_TFIDF
MODEL_META_PATH    = MODEL_DIR / "model_meta.json"

# -- Feature set (Section 3.3.3, Table 3.1): the models are trained on the
#    47 engineered features. TF-IDF term features are an optional extension
#    and are OFF by default so that the deployed model matches the thesis. -----
USE_TFIDF          = os.getenv("ODANE_USE_TFIDF", "0") == "1"
TFIDF_MAX_FEATURES = 5000
TFIDF_NGRAM_RANGE  = (1, 2)
MAX_BODY_LENGTH    = 50_000

# -- Decision thresholds (Section 5.2.2) --------------------------------------
PHISHING_THRESHOLD = 0.52   # decision threshold on the calibrated XGBoost probability
CONF_HIGH          = 0.85   # high-confidence tier  (> 0.85)  -> automated action
CONF_MEDIUM        = 0.65   # medium tier (0.65-0.85)          -> secondary verification
                            # low tier    (< 0.65)              -> analyst review queue
QUARANTINE_THRESH  = 0.65   # actions: BLOCK >= 0.85, QUARANTINE >= 0.65,
                            #          REVIEW >= 0.52, ALLOW < 0.52

# -- Severity levels (Section 5.3.3): Critical, High, Medium, Low, Informational
SEVERITY_LEVELS = [
    ("CRITICAL",      0.90),   # high-confidence phishing (> 0.90)
    ("HIGH",          0.75),
    ("MEDIUM",        PHISHING_THRESHOLD),
    ("LOW",           0.35),   # borderline
    ("INFORMATIONAL", 0.00),   # legitimate, shown for awareness only
]

# -- Hyperparameters: final values reported in Chapter 4 ----------------------
# XGBoost (Section 4.2.4): 300 rounds, learning rate 0.05, max depth 8,
# min child weight 3, subsample 0.8, colsample_bytree 0.8, L2 lambda 1.0
XGBOOST_PARAMS = {
    "n_estimators":     300,
    "learning_rate":    0.05,
    "max_depth":        8,
    "min_child_weight": 3,
    "subsample":        0.8,
    "colsample_bytree": 0.8,
    "reg_lambda":       1.0,
    "reg_alpha":        0.0,
    "eval_metric":      "logloss",
    "tree_method":      "hist",
    "random_state":     42,
    "n_jobs":           4,     # Section 5.2.1: 4 threads per prediction request
}
XGB_EARLY_STOPPING_ROUNDS = 20  # Section 3.3.4.2: early stopping, patience 20

# Random Forest (Section 4.2.3): 200 trees, max depth 25, sqrt features,
# min samples split 10, bootstrap with out-of-bag estimate;
# cost-sensitive class weighting (Section 3.3.4.2)
RF_PARAMS = {
    "n_estimators":      200,
    "max_depth":         25,
    "min_samples_split": 10,
    "max_features":      "sqrt",
    "bootstrap":         True,
    "oob_score":         True,
    "class_weight":      "balanced",
    "random_state":      42,
    "n_jobs":            -1,
}

# Logistic Regression (Section 4.2.2): L2, C = 0.15, lbfgs, 1,000 iterations,
# standardised inputs (Section 3.3.4.2)
LR_PARAMS = {
    "C":            0.15,
    "solver":       "lbfgs",
    "max_iter":     1000,
    "random_state": 42,
}

# Decision Tree (Section 4.2.1): max depth 18, min samples split 45,
# min samples leaf 20, Gini impurity
DT_PARAMS = {
    "max_depth":         18,
    "min_samples_split": 45,
    "min_samples_leaf":  20,
    "criterion":         "gini",
    "random_state":      42,
}

# Bayesian search spaces (Section 3.3.4.2), used only with `train.py --tune`
SEARCH_SPACES = {
    "xgboost": {
        "learning_rate":    (0.01, 0.3, "log-uniform"),
        "max_depth":        (3, 15),
        "subsample":        (0.6, 1.0),
        "colsample_bytree": (0.6, 1.0),
        "reg_alpha":        (1e-6, 10.0, "log-uniform"),
        "reg_lambda":       (1e-6, 10.0, "log-uniform"),
    },
    "random_forest": {
        "n_estimators":      (50, 500),
        "max_depth":         (5, 20),
        "min_samples_split": (2, 20),
        "min_samples_leaf":  (1, 10),
    },
    "logistic_regression": {"C": (0.001, 100.0, "log-uniform")},
    "decision_tree": {
        "max_depth":         (5, 25),
        "min_samples_split": (2, 50),
        "min_samples_leaf":  (1, 20),
        "ccp_alpha":         (0.0, 0.01),
    },
}
BAYES_ITERATIONS = 100   # Section 4.2: 100 iterations per algorithm
BAYES_CV_FOLDS   = 5     # Section 3.3.4.2: 5-fold stratified CV inside the search

# -- Data split and validation (Table 4.1, Section 3.3.4.3) -------------------
TRAIN_SPLIT      = 0.80
VALIDATION_SPLIT = 0.15
TEST_SPLIT       = 0.05
CV_FOLDS         = 10
BOOTSTRAP_ITERS  = 1000   # Section 4.3.1: bootstrap confidence intervals
RANDOM_STATE     = 42

# -- Production behaviour (Section 5.2.1) -------------------------------------
FEATURE_CACHE_SIZE = 10_000          # LRU cache of feature vectors / results
REDIS_URL          = os.getenv("REDIS_URL", "")   # optional shared cache
WARMUP_REQUESTS    = 5

# -- API (Section 5.1.4, Table 5.1) -------------------------------------------
API_HOST        = os.getenv("ODANE_HOST", "0.0.0.0")
API_PORT        = int(os.getenv("ODANE_PORT", "8000"))
API_VERSION     = "v1"
MODEL_VERSION   = "odane-guard-xgb-1.0"
API_TITLE       = "Odane Guard - Phishing Detection API"
API_DESCRIPTION = (
    "Real-time phishing email detection. A calibrated XGBoost model over 47 "
    "engineered features determines every verdict; Random Forest, Logistic "
    "Regression and Decision Tree scores are reported as advisory reference "
    "values only. Per-email SHAP explanations are returned with each verdict."
)
# JWT authentication (Section 5.1.4: RS256). Enabled only when a public key is set.
JWT_PUBLIC_KEY   = os.getenv("ODANE_JWT_PUBLIC_KEY", "")
JWT_ALGORITHM    = "RS256"
CORS_ORIGINS     = os.getenv("ODANE_CORS_ORIGINS", "*").split(",")

# -- Threat intelligence and geolocation (Sections 5.3.1-5.3.2) ---------------
# Optional: each source is used only when configured.
VIRUSTOTAL_API_KEY = os.getenv("VIRUSTOTAL_API_KEY", "")
URLHAUS_AUTH_KEY   = os.getenv("URLHAUS_AUTH_KEY", "")
URLSCAN_API_KEY    = os.getenv("URLSCAN_API_KEY", "")     # optional: urlscan.io search works without it
ABUSEIPDB_API_KEY  = os.getenv("ABUSEIPDB_API_KEY", "")
GEOIP_DB_PATH      = os.getenv("GEOIP_DB_PATH", "")   # MaxMind GeoLite2/GeoIP2 City .mmdb
GEO_FALLBACK_URL   = "https://ipwho.is/{ip}"           # used when no MaxMind database
NETWORK_TIMEOUT_S  = 4.0

# -- Lexicons used by the feature extractor (Table 3.1) -----------------------
URGENT_KEYWORDS = [
    "urgent", "immediately", "act now", "expires", "suspended",
    "verify", "confirm", "update", "alert", "warning", "limited time",
    "click here", "login", "account", "password", "security",
]
SUSPICIOUS_TLDS = [
    ".xyz", ".top", ".click", ".loan", ".work", ".gq", ".ml",
    ".cf", ".ga", ".tk", ".pw", ".cc", ".biz",
]
FREE_EMAIL_PROVIDERS = [
    "gmail.com", "yahoo.com", "hotmail.com", "outlook.com",
    "aol.com", "protonmail.com", "mail.com",
]
URL_SHORTENERS = [
    "bit.ly", "tinyurl", "goo.gl", "ow.ly", "t.co",
    "buff.ly", "is.gd", "short.link", "rebrand.ly",
]
NEGATIVE_TERMS = [
    "suspended", "terminated", "blocked", "illegal", "fraud",
    "unauthorized", "detected", "threat", "violated", "compromised",
]
