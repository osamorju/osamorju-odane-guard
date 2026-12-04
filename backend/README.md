# Odane Guard - back-end

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.11-3776AB?style=flat-square&logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.110+-009688?style=flat-square&logo=fastapi&logoColor=white">
  <img alt="XGBoost" src="https://img.shields.io/badge/XGBoost-2.0+-EB5424?style=flat-square">
  <img alt="scikit-learn" src="https://img.shields.io/badge/scikit--learn-1.4+-F7931E?style=flat-square&logo=scikitlearn&logoColor=white">
  <img alt="SHAP" src="https://img.shields.io/badge/SHAP-explanations-8A2BE2?style=flat-square">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-ready-2496ED?style=flat-square&logo=docker&logoColor=white">
</p>

Real-time phishing email detection API for the PhD thesis *Real-Time Phishing Email
Detection Using XGBoost Machine Learning Technique* (Jude Osamor, Glasgow Caledonian University).

## What it does

| Thesis | Implementation |
|---|---|
| Table 3.1 - 47 engineered features | `models/feature_extractor.py` |
| Section 4.1, Table 4.1 - stratified 80/15/5 split | `models/trainer.py` |
| Section 3.3.4 - DT, LR, RF, XGBoost; Chapter 4 hyperparameters; optional Bayesian search (100 iterations, 5-fold) | `config.py`, `models/trainer.py` (`--tune`) |
| Section 3.3.4.3 - 10-fold stratified cross-validation | `models/trainer.py` |
| Chapter 4 statistics - bootstrap CIs, DeLong AUC CIs, Youden thresholds, McNemar, Cohen's h, confidence tiers, calibration, KS tests, correlation matrix, global SHAP | `models/evaluation.py`, `reports/evaluation_report.json`, `reports/tables.md` |
| Chapter 4 figures 4.3-4.10, 4.12 | `tools/make_figures.py` (`train.py --figures`) |
| Section 5.2.2 - Platt-calibrated XGBoost, threshold 0.52, confidence tiers 0.85/0.65 | `models/predictor.py`, `config.py` |
| Sections 3.3.6, 5.1.1 - XGBoost is the only decision model; RF, LR, DT are advisory reference scores | `models/predictor.py` |
| Section 5.2.1 - native XGBoost binary model file, warm-up, 10,000-entry LRU cache, 4 threads | `models/predictor.py`, `config.py` |
| Section 5.3.3 - five severity levels (Critical ... Informational) | `config.py` |
| Sections 5.3.1-5.3.2 - URL structure, typosquatting and homograph checks, DNS, reverse DNS, TLS certificate, IP geolocation and ASN, URLhaus / VirusTotal | `models/url_analyser.py` |
| Table 5.1 - `/classify`, `/result/{task_id}`, `/bulk`, `/domain/{domain}`, `/health` | `api/routes.py` |
| Section 5.1.4 - RS256 JWT, RFC 7807 errors, audit metadata (model version, feature checksum) | `main.py`, `api/routes.py` |
| Sections 5.4.1, 5.4.3 - SIEM export (CSV, CEF), monitoring metrics | `utils/logger.py` |

## Run

```bash
pip install -r requirements.txt
python train.py --dataset data/emails.csv --figures     # trains, evaluates, writes reports/
uvicorn main:app --host 0.0.0.0 --port 8000
```

* API documentation: http://localhost:8000/docs
* Live tester: http://localhost:8000/tester

## Building the dataset from your own mail

```bash
git clone --depth 1 https://github.com/rf-peixoto/phishing_pot        # phishing emails (CC BY-NC 4.0)
python tools/build_dataset.py --legit exports/ --phishing phishing_pot/email --since 2020-01-01 --balance --out data/
python train.py --dataset data/dataset.csv --figures
```

`exports/` holds legitimate received mail (.eml, .mbox or Outlook .msg) from 2020 onwards. Both classes are
kept in the same period, and `data/build_report.md` checks that the header features are comparable.
`data/features_47.csv` contains only the 47 feature values and labels; `data/dataset.csv` contains email text
and must stay private.

## Benchmark (Chapter 5 figures)

```bash
python tools/benchmark.py --dataset data/emails.csv --n 2000
```

Times every processing stage (parsing, cleaning, feature extraction, XGBoost + calibration,
reference models, SHAP, API end-to-end) at the median / 95th / 99th percentile, the model file
size and load time (native vs pickle), XGBoost threads, the LRU cache, throughput for 1 and N
processes and memory. Writes `reports/benchmark.json` and `reports/benchmark.md`; run it on the
machine you report in the thesis.

## Docker

```bash
docker build -t odane-guard .
docker run -p 8000:8000 -v "$PWD/models/saved:/app/models/saved" odane-guard
```

## Live tester without a server

`train.py` also writes `reports/odane_guard_tester_standalone.html`: the tester with the trained
model built in. Open it by double-clicking; nothing needs to be running and no email leaves the
computer. It runs a JavaScript port of the feature extractor, scaler, XGBoost trees, Platt
calibration, threshold, reference models and TreeSHAP, and `tools/build_standalone_tester.py`
refuses to write the file unless the exported model reproduces the trained one. In testing on 317
emails it matched the API exactly (all 47 features, probabilities, verdicts, severity, action,
feature checksum; SHAP to 1e-6). Rebuild it at any time with `python tools/build_standalone_tester.py`.

The tester chooses its source automatically and shows it in the status pill:

| Pill | Source of results |
|---|---|
| API ONLINE | the running back-end |
| IN-BROWSER MODEL | the trained model embedded in the file |
| RUNNING IN YOUR BROWSER | no trained model yet: the 47 features and the indicators they reveal, no score |

In-browser URL checks use the same structural rules as the back-end, DNS-over-HTTPS (Google /
Cloudflare), ipwho.is and urlscan.io public search. VirusTotal, URLhaus and AbuseIPDB verdicts and TLS
certificates need the back-end (their APIs need keys and, for AbuseIPDB, refuse browser requests); without
it the tester links to each service's own page for the URL.
Add `?mode=browser` to force the embedded model even when the API is up.

Dataset CSV: `raw_email,label` (preferred - full headers give the SPF/DKIM/DMARC and routing
features) or `subject,body,sender,label`. Labels: `1`/`phishing` or `0`/`legitimate`.

## Configuration (environment variables)

| Variable | Purpose |
|---|---|
| `ODANE_JWT_PUBLIC_KEY` | PEM public key; enables RS256 bearer-token authentication |
| `ODANE_CORS_ORIGINS` | comma-separated allowed origins (default `*`) |
| `GEOIP_DB_PATH` | MaxMind GeoLite2/GeoIP2 City `.mmdb` (needs `pip install geoip2`); otherwise ipwho.is is used |
| `VIRUSTOTAL_API_KEY` | VirusTotal domain verdict (free key: virustotal.com) |
| `URLHAUS_AUTH_KEY` | URLhaus malware-URL listing (free key: auth.abuse.ch) |
| `ABUSEIPDB_API_KEY` | AbuseIPDB abuse-confidence score for the site's IP (free key: abuseipdb.com) |
| `URLSCAN_API_KEY` | optional; urlscan.io public scan search works without it, a key raises the quota |
| `ODANE_USE_TFIDF=1` | optional extension: add 5,000 TF-IDF terms to the 47 features (off by default, to match the thesis) |
| `ODANE_MODEL_DIR`, `ODANE_REPORT_DIR` | alternative model / report folders |

## Notes

* The structural URL score from `/domain` and `/url` is a transparent rule set, reported
  separately from the XGBoost email verdict.
* Timings: `model_ms` is model inference only; `feature_ms` is feature extraction;
  `inference_time_ms` is the whole request including SHAP.

### 47 features from the notebook's original emails

`tools/build_47_from_notebook_sources.py` computes the 47 Table 3.1 features for the same raw emails `Phishing_mail.ipynb` used (SpamAssassin `easy_ham_2`, `hard_ham`, and the `phishingMails` folder):

    python tools/build_47_from_notebook_sources.py --ham easy_ham_2.tar.bz2 hard_ham.tar.bz2 --phishing Tar/phishingMails/phishingMails --out data/

Share only `data/features_47.csv`. Read `data/build_report.md` for the same-period header check.
