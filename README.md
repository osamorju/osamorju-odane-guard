<h1 align="center">Odane Guard</h1>

<p align="center"><b>Real-time phishing email detection using XGBoost</b><br>PhD research by Jude Osamor, Glasgow Caledonian University</p>

<p align="center">
  <a href="https://www.gcu.ac.uk/"><img alt="PhD Thesis" src="https://img.shields.io/badge/PhD_Thesis-Glasgow_Caledonian_University-5a2d82?style=flat"></a>
  <a href="LICENSE"><img alt="License" src="https://img.shields.io/badge/License-Apache_2.0-blue?style=flat&logo=apache&logoColor=white"></a>
  <a href="https://github.com/osamorju/osamorju-odane-guard/commits/main"><img alt="Last commit" src="https://img.shields.io/github/last-commit/osamorju/osamorju-odane-guard?style=flat"></a>
  <a href="#repository-structure"><img alt="Top language" src="https://img.shields.io/github/languages/top/osamorju/osamorju-odane-guard?style=flat"></a>
</p>

<p align="center">
  <a href="https://www.python.org/"><img alt="Python" src="https://img.shields.io/badge/Python-3.11-3776AB?style=flat&logo=python&logoColor=white"></a>
  <a href="https://fastapi.tiangolo.com/"><img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.110+-009688?style=flat&logo=fastapi&logoColor=white"></a>
  <a href="https://xgboost.readthedocs.io/"><img alt="XGBoost" src="https://img.shields.io/badge/XGBoost-2.0+-EB5424?style=flat"></a>
  <a href="https://scikit-learn.org/"><img alt="scikit-learn" src="https://img.shields.io/badge/scikit--learn-1.4+-F7931E?style=flat&logo=scikitlearn&logoColor=white"></a>
  <a href="https://shap.readthedocs.io/"><img alt="SHAP" src="https://img.shields.io/badge/SHAP-explainable_AI-8A2BE2?style=flat"></a>
  <a href="#3-run-with-docker"><img alt="Docker" src="https://img.shields.io/badge/Docker-ready-2496ED?style=flat&logo=docker&logoColor=white"></a>
</p>

<p align="center">
  <a href="https://react.dev/"><img alt="React" src="https://img.shields.io/badge/React-19-61DAFB?style=flat&logo=react&logoColor=black"></a>
  <a href="https://www.typescriptlang.org/"><img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-5-3178C6?style=flat&logo=typescript&logoColor=white"></a>
  <a href="https://vite.dev/"><img alt="Vite" src="https://img.shields.io/badge/Vite-build-646CFF?style=flat&logo=vite&logoColor=white"></a>
  <a href="https://tailwindcss.com/"><img alt="Tailwind CSS" src="https://img.shields.io/badge/Tailwind_CSS-3-06B6D4?style=flat&logo=tailwindcss&logoColor=white"></a>
  <a href="#4-install-the-chrome-extension"><img alt="Chrome" src="https://img.shields.io/badge/Chrome-Manifest_V3-4285F4?style=flat&logo=googlechrome&logoColor=white"></a>
  <a href="#5-outlook-add-in-and-dashboard"><img alt="Outlook" src="https://img.shields.io/badge/Outlook-add--in-0078D4?style=flat&logo=microsoftoutlook&logoColor=white"></a>
</p>

<p align="center">
  <a href="dataset/feature_definitions_47.csv"><img alt="Features" src="https://img.shields.io/badge/Features-47_engineered-2ea44f?style=flat"></a>
  <a href="backend/models"><img alt="Model" src="https://img.shields.io/badge/Model-calibrated_XGBoost-2ea44f?style=flat"></a>
  <a href="#datasets"><img alt="Dataset" src="https://img.shields.io/badge/Dataset-14,039_emails-2ea44f?style=flat"></a>
</p>

<p align="center">
  <a href="#overview">Overview</a> &middot;
  <a href="#how-it-works">How it works</a> &middot;
  <a href="#results">Results</a> &middot;
  <a href="#quick-start">Quick start</a> &middot;
  <a href="#api-reference">API</a> &middot;
  <a href="#datasets">Datasets</a> &middot;
  <a href="#reproducing-the-thesis-results">Reproducing</a> &middot;
  <a href="#repository-structure">Structure</a> &middot;
  <a href="#citation">Citation</a>
</p>

---

## Overview

Phishing emails remain one of the most common ways into an organisation. Rule-based filters and blocklists react to attacks that have already been seen, and many machine-learning detectors are evaluated offline but never deployed. **Odane Guard** is a working, real-time phishing email detector built for the PhD thesis *Real-Time Phishing Email Detection Using XGBoost Machine Learning Technique* (Jude Osamor, Glasgow Caledonian University).

It reads an email, computes **47 engineered features** from its headers, content, links and language, scores it with a **calibrated XGBoost model**, and returns a verdict, a severity level, a recommended action and a **SHAP explanation** of which features drove the decision, typically in a few milliseconds of model time.

**What you get in this repository**

- A production-style **FastAPI back-end** with authentication, batch scanning, URL and domain analysis, monitoring metrics and SIEM export (CSV and CEF).
- Three **front-ends**: a Chrome extension for Gmail, Outlook.com and Yahoo Mail, an Outlook add-in, and an analyst dashboard.
- A **standalone tester**: a single HTML file that runs the scanner in a browser with no installation.
- **Pre-trained models**, the **datasets**, the **notebooks**, and the scripts that reproduce the figures, tables and SHAP analysis reported in the thesis.

## How it works

<p align="center">
  <a href="dataset/feature_definitions_47.csv"><img alt="Header" src="https://img.shields.io/badge/Header-12_features-1f5f99?style=flat-square"></a>
  <a href="dataset/feature_definitions_47.csv"><img alt="Content" src="https://img.shields.io/badge/Content-11_features-d9822b?style=flat-square"></a>
  <a href="dataset/feature_definitions_47.csv"><img alt="URL" src="https://img.shields.io/badge/URL-14_features-3a9a5b?style=flat-square"></a>
  <a href="dataset/feature_definitions_47.csv"><img alt="Linguistic" src="https://img.shields.io/badge/Linguistic-10_features-8e5bb5?style=flat-square"></a>
</p>

```mermaid
flowchart LR
    subgraph Clients
        A1[Chrome extension<br/>Gmail / Outlook.com / Yahoo]
        A2[Outlook add-in]
        A3[Standalone tester]
        A4[Analyst dashboard]
    end
    subgraph API["Odane Guard API (FastAPI)"]
        B1[Parse and clean email] --> B2[47-feature extractor]
        B2 --> B3[Scaler]
        B3 --> B4[XGBoost + Platt calibration]
        B4 --> B5{p >= 0.52?}
        B5 -->|yes| B6[PHISHING<br/>severity + action]
        B5 -->|no| B7[LEGITIMATE]
        B4 --> B8[SHAP explanation]
        B2 -.-> B9[Reference models<br/>RF, LR, DT - advisory only]
        U1[URL and domain analyser] 
    end
    A1 & A2 & A3 --> B1
    B6 & B7 & B8 --> L[Verdict log]
    L --> A4
    L --> S[SIEM export<br/>CSV / CEF]
```

1. **Parsing.** The email is parsed as RFC 5322 (headers and body). HTML is stripped to text; links are extracted.
2. **Feature extraction** (`backend/models/feature_extractor.py`, thesis Table 3.1). 47 features in four groups:
   - **Header** - SPF/DKIM/DMARC results, Reply-To mismatch, free-mail sender, sender-domain length, entropy and digits, number of Received hops, presence of X-Mailer, display name and Return-Path.
   - **Content** - body and subject length, word count, HTML use and tag density, urgency and account-related terms, currency mentions, attachment mentions, exclamation and question marks.
   - **URL** - number of links and domains, link length, IP-address links, suspicious top-level domains, `@` in links, http vs https, domain entropy, special characters, URL shorteners, subdomain depth.
   - **Linguistic** - readability, vocabulary richness, word length, sentence count, capitalised words, first- and second-person pronouns, long tokens, character entropy, negative-sentiment terms.
3. **Decision.** The features are scaled and scored by XGBoost (300 trees, learning rate 0.05, maximum depth 8). Platt scaling turns the score into a probability; an email is flagged as phishing at **p >= 0.52**.
4. **Response.** The API returns the verdict, probability, confidence, one of five **severity levels** (Critical to Informational), a recommended **action** (BLOCK at p >= 0.85, QUARANTINE at p >= 0.65, REVIEW at p >= 0.52, otherwise ALLOW), a confidence tier (HIGH, MEDIUM or LOW) and the **SHAP** contribution of each feature. Random Forest, Logistic Regression and Decision Tree scores are returned for reference only; **XGBoost alone decides the verdict**.
5. **Links and domains.** `/domain` and `/url` run a separate, transparent rule set: URL structure, typosquatting and homograph checks, DNS and reverse DNS, TLS certificate, IP geolocation and ASN, and (with API keys) URLhaus, VirusTotal and AbuseIPDB.

## Results

<p align="center">
  <a href="backend/reports/evaluation_report.json"><img alt="XGBoost accuracy" src="https://img.shields.io/badge/XGBoost_accuracy-99.7%-2ea44f?style=flat-square"></a>
  <a href="backend/reports/evaluation_report.json"><img alt="AUC" src="https://img.shields.io/badge/AUC-1.000-2ea44f?style=flat-square"></a>
  <a href="backend/reports/evaluation_report.json"><img alt="False negatives" src="https://img.shields.io/badge/False_negatives-0_of_409-2ea44f?style=flat-square"></a>
  <a href="backend/reports/evaluation_report.json"><img alt="Model time" src="https://img.shields.io/badge/Model_time-0.25_ms_per_email-6a737d?style=flat-square"></a>
</p>

**Models in this repository** (`backend/models/saved/`), trained on `dataset/features_47.csv` with a stratified 80/15/5 split (seed 42) and evaluated on the 702-email test set (293 legitimate, 409 phishing):

| Model | Accuracy | Precision | Recall | F1 | AUC | False positives | False negatives | 10-fold CV accuracy |
|---|---|---|---|---|---|---|---|---|
| **XGBoost (deployed)** | **99.72%** | 99.76% | 99.66% | 99.71% | 1.000 | 2 | 0 | 99.66% |
| Random Forest | 99.86% | 99.88% | 99.83% | 99.85% | 1.000 | 1 | 0 | 99.45% |
| Decision Tree | 98.86% | 98.88% | 98.78% | 98.83% | 0.994 | 5 | 3 | 98.16% |
| Logistic Regression | 97.58% | 97.35% | 97.73% | 97.52% | 0.996 | 4 | 13 | 97.53% |

XGBoost was chosen for deployment because it combines near-top accuracy with the lowest latency of the ensemble models: about 0.25 ms per email for a single prediction, against about 37 ms for Random Forest, with a 0.5 MB model file against 5.6 MB. The full evaluation (bootstrap and DeLong confidence intervals, McNemar tests, calibration, timing) is in `backend/reports/evaluation_report.json`.

The thesis (Chapters 4 and 5) also reports results from the compiled 49,000-email dataset (XGBoost 96.8% accuracy) and from a six-month production pilot (95.4% accuracy). Section 4.1.1 of the thesis explains which dataset underlies each result.

> **Important limitation.** On `features_47.csv`, the strongest predictors are header-presence flags such as `has_return_path` and `has_display_name` (for example, a Return-Path header is present in 98.4% of the phishing emails but only 27.6% of the legitimate ones). This mostly reflects how the two source collections were gathered - the legitimate emails come from the 2002-2003 SpamAssassin public corpus - rather than phishing itself, and it inflates the scores above. In practice, **always send the full raw email with its headers** (`raw_email`); an email scanned from its subject and body alone lacks these headers and can be under-scored. Retraining on legitimate and phishing mail from the same period (`backend/tools/build_dataset.py --since`) is recommended before real-world use.

## Quick start

<p align="center">
  <a href="https://www.python.org/"><img alt="Python" src="https://img.shields.io/badge/Python-3.11-3776AB?style=flat-square&logo=python&logoColor=white"></a>
  <a href="https://nodejs.org/"><img alt="Node.js" src="https://img.shields.io/badge/Node.js-LTS-339933?style=flat-square&logo=nodedotjs&logoColor=white"></a>
  <a href="https://pnpm.io/"><img alt="pnpm" src="https://img.shields.io/badge/pnpm-extension_build-F69220?style=flat-square&logo=pnpm&logoColor=white"></a>
</p>

### 1. Try it with no installation

Open `tester/odane_guard_tester.html` in any modern browser, paste an email (ideally with its full headers) or a URL, and scan. Nothing leaves your computer.

### 2. Run the API with the pre-trained models

```bash
git clone https://github.com/osamorju/osamorju-odane-guard.git
cd osamorju-odane-guard/backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # optional: add API keys
uvicorn main:app --host 0.0.0.0 --port 8000 --env-file .env
```

- Interactive API documentation: <http://localhost:8000/docs>
- Live tester served by the API: <http://localhost:8000/tester>

Scan the example phishing email in `examples/` (in a second terminal, from the repository root):

```bash
python examples/scan.py examples/phishing_example.eml
```

Output with the committed models:

```
Verdict:     PHISHING  (p = 0.966, threshold 0.52)
Confidence:  HIGH   Severity: CRITICAL   Action: BLOCK
Top reasons (SHAP):
  word_count                   -1.68  -> legitimate
  has_return_path              +1.35  -> phishing
  exclamation_count            +0.95  -> phishing
  sender_domain_digits         +0.88  -> phishing
  has_display_name             +0.57  -> phishing
```

The same request with `curl` (any JSON body with a `raw_email` field, or `subject`, `body` and `sender`):

```bash
curl -X POST http://localhost:8000/api/v1/scan -H "Content-Type: application/json" \
     -d '{"raw_email": "From: ...\nSubject: ...\n\nbody text"}'
```

### 3. Run with Docker

```bash
cd backend
docker build -t odane-guard .
docker run -p 8000:8000 odane-guard
```

### 4. Install the Chrome extension

```bash
cd frontend/browser-extension
pnpm install
pnpm extension:build
```

Open `chrome://extensions`, turn on **Developer mode**, click **Load unpacked** and choose the `dist` folder. Open an email in Gmail, Outlook.com or Yahoo Mail and click the Odane Guard icon.

### 5. Outlook add-in and dashboard

```bash
cd frontend
npm install
npm run certs      # local HTTPS certificates required by Office add-ins
npm start          # https://localhost:3000/dashboard/ and /outlook-addin/taskpane.html
```

In Outlook, choose **Get Add-ins -> My add-ins -> Add a custom add-in** and select `frontend/outlook-addin/manifest.xml`. See `frontend/README.md` for details.

## API reference

<p align="center">
  <a href="#api-reference"><img alt="OpenAPI" src="https://img.shields.io/badge/OpenAPI-/docs-6BA539?style=flat-square&logo=openapiinitiative&logoColor=white"></a>
  <a href="#configuration"><img alt="Auth" src="https://img.shields.io/badge/Auth-RS256_JWT_(optional)-000000?style=flat-square&logo=jsonwebtokens&logoColor=white"></a>
  <a href="https://www.rfc-editor.org/rfc/rfc7807"><img alt="Errors" src="https://img.shields.io/badge/Errors-RFC_7807-6a737d?style=flat-square"></a>
</p>

All endpoints are under `/api/v1`.

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/scan` | Classify one email and return the verdict at once |
| `POST` | `/scan/batch` | Classify up to 100 emails at once |
| `POST` | `/classify` | Queue one email for classification (returns a task ID) |
| `GET` | `/result/{task_id}` | Fetch the result of a queued classification |
| `POST` | `/bulk` | Queue a batch of emails |
| `GET` | `/domain/{domain}`, `/url` | Reputation and structure analysis of a domain or full URL |
| `GET` | `/features/{prediction_id}` | SHAP explanation for a past prediction |
| `POST` | `/feedback` | Report a wrong verdict (for retraining) |
| `GET` | `/metrics`, `/detections` | Live monitoring figures and recent detections |
| `GET` | `/models/evaluation` | The evaluation report written by training |
| `GET` | `/export/csv`, `/export/cef` | SIEM export of the verdict log |
| `GET` | `/health`, `/status` | Service status, loaded models and threshold |

### Configuration

Copy `backend/.env.example` to `backend/.env`, fill in what you need and start the server with `--env-file .env` (or set the variables in your shell or Docker). Every key is optional; without them the API still classifies emails, and the link checks use free public sources.

| Variable | Purpose |
|---|---|
| `ODANE_JWT_PUBLIC_KEY` | PEM public key; turns on RS256 bearer-token authentication |
| `ODANE_CORS_ORIGINS` | Allowed origins, comma-separated (default `*`) |
| `VIRUSTOTAL_API_KEY`, `URLHAUS_AUTH_KEY`, `ABUSEIPDB_API_KEY`, `URLSCAN_API_KEY` | Threat-intelligence look-ups for links and domains |
| `GEOIP_DB_PATH` | MaxMind GeoLite2 City database for IP geolocation |
| `REDIS_URL` | Optional shared cache |
| `ODANE_MODEL_DIR`, `ODANE_REPORT_DIR` | Other folders for models and reports |
| `ODANE_USE_TFIDF=1` | Optional extension: add 5,000 TF-IDF terms to the 47 features |

Real API keys are never committed: `.env` is listed in `.gitignore`.

## Datasets

<p align="center">
  <a href="dataset"><img alt="Emails" src="https://img.shields.io/badge/Emails-14,039_unique-2ea44f?style=flat-square"></a>
  <a href="dataset"><img alt="Legitimate" src="https://img.shields.io/badge/Legitimate-5,866-2ea44f?style=flat-square"></a>
  <a href="dataset"><img alt="Phishing" src="https://img.shields.io/badge/Phishing-8,173-d73a49?style=flat-square"></a>
  <a href="dataset/build_report.md"><img alt="Duplicates removed" src="https://img.shields.io/badge/Duplicates_removed-SHA--256-6a737d?style=flat-square"></a>
</p>

| File | Contents |
|---|---|
| `dataset/features_47.csv` | The 47 features for each of the 14,039 unique emails, with `label` (1 = phishing, 0 = legitimate), `year` and `source` folder |
| `dataset/feature_definitions_47.csv` | Name, category and definition of every feature (thesis Table 3.1) |
| `dataset/emails.csv` | Earlier spam/legitimate text dataset used in exploratory work: 5,728 emails (1,368 spam, 4,360 legitimate), columns `text` and `spam` |
| `dataset/mails_dataset.csv` | Earlier exploratory feature dataset built by `notebooks/Phishing_mail.ipynb` (14,358 emails, 28 features) |
| `dataset/raw/` | Raw message archives the features were computed from |
| `dataset/build_report.md` | Counts, duplicates removed and a header-feature check |

**Sources.** Legitimate emails: the `easy_ham_2` (5,635 kept) and `hard_ham` (231 kept) sets of the [SpamAssassin public corpus](https://spamassassin.apache.org/old/publiccorpus/). Phishing emails: the `phishingMails` collection (8,173 kept). Exact duplicates (same SHA-256 of the message text) were removed before features were computed.

**Privacy.** `emails.csv` and the raw archives contain original message text, including names and email addresses as they appear in the source collections. `features_47.csv` contains only numbers and labels.

## Reproducing the thesis results

<p align="center">
  <a href="https://pandas.pydata.org/"><img alt="pandas" src="https://img.shields.io/badge/pandas-data-150458?style=flat-square&logo=pandas&logoColor=white"></a>
  <a href="https://numpy.org/"><img alt="NumPy" src="https://img.shields.io/badge/NumPy-arrays-013243?style=flat-square&logo=numpy&logoColor=white"></a>
  <a href="https://matplotlib.org/"><img alt="Matplotlib" src="https://img.shields.io/badge/Matplotlib-figures-11557c?style=flat-square"></a>
  <a href="https://scipy.org/"><img alt="SciPy" src="https://img.shields.io/badge/SciPy-statistics-8CAAE6?style=flat-square&logo=scipy&logoColor=white"></a>
  <a href="https://shap.readthedocs.io/"><img alt="SHAP" src="https://img.shields.io/badge/SHAP-TreeExplainer-8A2BE2?style=flat-square"></a>
</p>

**Retrain the committed models** from `dataset/features_47.csv`: run `thesis_figures_and_tables/shap/1_train_from_features.py` (below); it writes the models and `evaluation_report.json` shown in [Results](#results).

**Train on a dataset of raw emails** (built with `backend/tools/build_dataset.py`)

```bash
cd backend
python train.py --dataset data/dataset.csv --figures        # dataset.csv from tools/build_dataset.py (raw_email,label)
python tools/benchmark.py --dataset data/dataset.csv --n 2000  # latency and throughput (Chapter 5)
```

**Chapter 4 feature analysis** (Figures 4.1-4.2, Table 4.3, Appendix D):

```bash
python thesis_figures_and_tables/regenerate_ch4_figures.py --features dataset/features_47.csv --out thesis_figures_and_tables/
```

**SHAP analysis** (Section 4.5, Figures 4.8 and 4.9a-c, Tables 4.17-4.21):

```bash
pip install shap
cd thesis_figures_and_tables/shap
python 1_train_from_features.py
python 2_shap_analysis.py
python 3_fig4_8_global_importance.py
python 4_fig4_9_local_examples.py
```

These reproduce the committed `shap_results.json` exactly (base value 0.28 log-odds; header-based features 52.5% of total mean |SHAP|).

**Rebuild the dataset from raw email**

```bash
python backend/tools/build_47_from_notebook_sources.py \
    --ham easy_ham_2.tar.bz2 hard_ham.tar.bz2 --phishing phishingMails/ --out data/
```

To build a dataset from your own mailbox (both classes from the same period), see `backend/tools/build_dataset.py` and `backend/README.md`.

## Repository structure

```
osamorju-odane-guard/
|-- backend/                      FastAPI service (Python)
|   |-- main.py                   app, authentication, rate limiting, /tester
|   |-- config.py                 hyperparameters, threshold, severity levels, environment variables
|   |-- train.py                  train and evaluate the four models
|   |-- api/                      routes.py (endpoints), schemas.py (request/response models)
|   |-- models/
|   |   |-- feature_extractor.py  the 47 features (thesis Listing A.1)
|   |   |-- trainer.py            training and evaluation (Listing A.2)
|   |   |-- predictor.py          real-time decision engine and SHAP (Listing A.3)
|   |   |-- url_analyser.py       URL and domain analysis (Listing A.4)
|   |   |-- evaluation.py         confidence intervals, DeLong, McNemar, calibration
|   |   `-- saved/                pre-trained models (XGBoost, RF, LR, DT, scaler, Platt calibrator)
|   |-- reports/                  evaluation_report.json
|   |-- tools/                    dataset builders, benchmark, table and figure generators, tester builder
|   |-- utils/logger.py           verdict log, monitoring statistics, CSV/CEF export
|   `-- Dockerfile
|-- frontend/
|   |-- browser-extension/        Chrome extension (React, TypeScript, Vite)
|   |-- outlook-addin/            Outlook add-in (Office.js)
|   `-- dashboard/                analyst dashboard (Chart.js)
|-- tester/odane_guard_tester.html  standalone scanner, no installation needed
|-- dataset/                      features, email text, raw archives, feature definitions
|-- examples/                     example phishing email and a scan script
|-- notebooks/                    exploratory notebooks
`-- thesis_figures_and_tables/    figures, tables and SHAP scripts used in the thesis
```

## Thesis map

Where each part of the thesis is implemented in this repository.


| Folder / file | Contents | Thesis reference |
|---|---|---|
| `backend/` | Python (FastAPI) service: 47-feature extractor, training and evaluation pipeline, calibrated XGBoost decision engine with SHAP explanations, URL analyser, logging and SIEM export, Dockerfile | Chapter 5, Sections 5.1-5.3; Appendix A, Listings A.1-A.4 |
| `backend/models/feature_extractor.py` | Computes the 47 engineered features | Table 3.1; Listing A.1 |
| `backend/models/trainer.py`, `backend/train.py` | Training and evaluation of Decision Tree, Logistic Regression, Random Forest and XGBoost | Chapter 4; Listing A.2 |
| `backend/models/predictor.py` | Real-time verdict (XGBoost only), advisory reference models, SHAP | Figure 3.5; Section 5.1; Listing A.3 |
| `backend/models/url_analyser.py` | URL and domain analysis | Listing A.4 |
| `backend/tools/` | Dataset builders, latency benchmark, table and figure generators, standalone tester builder | Chapter 4; Section 5.1.2 |
| `frontend/outlook-addin/` | Outlook add-in (task pane) | Section 5.4.3 |
| `frontend/dashboard/` | Analyst dashboard | Section 5.4 |
| `frontend/browser-extension/` | Odane Guard browser extension (Chrome, Manifest V3; React, TypeScript, Vite) that scans the email open in Gmail, Outlook or Yahoo Mail and shows the verdict panel. Copied from [OSAMOR19/odaneguard_extension](https://github.com/OSAMOR19/odaneguard_extension) at commit f9f62eb | Section 5.4; Appendix B, Figures B2-B3 |
| `tester/odane_guard_tester.html` | Odane Guard email and URL scanner: a single file that runs in a browser with no back-end | Appendix B |
| `dataset/features_47.csv` | The 47 features (Table 3.1) for the 14,039 unique emails (5,866 legitimate, 8,173 phishing), with `label` (1 = phishing), `year` and `source` folder. Contains no email text, names or addresses | Section 4.1.3, Figures 4.3-4.4, Table D.1 |
| `dataset/emails.csv` | Earlier spam/legitimate text dataset (5,728 emails; columns `text`, `spam`) used in exploratory work | - |
| `dataset/raw/hard_ham.tar.bz2` | SpamAssassin public-corpus `hard_ham` messages (raw) | Section 4.1.3 |
| `dataset/mails_dataset.csv` | Earlier exploratory dataset produced by `notebooks/Phishing_mail.ipynb` | - |
| `dataset/feature_definitions_47.csv` | Name, category and definition of each of the 47 features | Table 3.1 |
| `dataset/build_report.md` | Counts, duplicates removed and header-feature check for `features_47.csv` | - |
| `notebooks/Phishing_mail.ipynb` | Exploratory notebook that built `dataset/mails_dataset.csv` | - |
| `notebooks/Phishing_mail_with_outputs.ipynb` | The same notebook with its outputs | - |
| `notebooks/IMDP_python_dataset_classiification_using_LSTM.py` | Early LSTM classification experiment | - |
| `thesis_figures_and_tables/shap/` | Scripts and outputs for the SHAP analysis in Section 4.5 of the corrected thesis (Figure 4.8, Figures 4.9a-c, Tables 4.17-4.21) | Section 4.5 |
| `thesis_figures_and_tables/regenerate_ch4_figures.py` | Produces Figures 4.3 and 4.4 and Table D.1 from `features_47.csv` | Section 4.1.3-4.1.4; Appendix D |
| `thesis_figures_and_tables/figures/` | Figures 2.1, 3.1 and 3.5, and Chapter 4 figures. File names use the numbering of the submitted thesis; in the corrected thesis `fig4_3_boxplots.png` is Figure 4.1, `fig4_4_heatmap.png` Figure 4.2, `fig4_5.png` Figure 4.3, `fig4_6.png` Figure 4.4, `fig4_7.png` Figure 4.5 and `fig4_8.png` Figure 4.6 | - |
| `thesis_figures_and_tables/tables/` | Table D.1 (full 47 x 47 correlation matrix), Kolmogorov-Smirnov statistics for all 47 features, Table 4.3 summary | Table 4.3; Appendix D |

> File names in `thesis_figures_and_tables/figures/` follow the numbering of the submitted thesis. In the corrected thesis, `fig4_3_boxplots.png` is Figure 4.1, `fig4_4_heatmap.png` Figure 4.2, `fig4_5.png` Figure 4.3, `fig4_6.png` Figure 4.4, `fig4_7.png` Figure 4.5 and `fig4_8.png` Figure 4.6; the SHAP figures 4.8 and 4.9a-c are in `thesis_figures_and_tables/shap/`.

## Citation

If you use this code or data, please cite the thesis:

```bibtex
@phdthesis{osamor2026odaneguard,
  author = {Osamor, Jude},
  title  = {Real-Time Phishing Email Detection Using XGBoost Machine Learning Technique},
  school = {Glasgow Caledonian University},
  year   = {2026},
  url    = {https://github.com/osamorju/osamorju-odane-guard}
}
```

## Licence

Released under the [Apache License 2.0](LICENSE). The SpamAssassin corpus and other third-party data keep their original terms.

## Author

<p align="center">
  <a href="https://github.com/osamorju"><img alt="Author" src="https://img.shields.io/badge/Author-Jude_Osamor-5a2d82?style=flat-square"></a>
  <a href="https://www.gcu.ac.uk/"><img alt="Institution" src="https://img.shields.io/badge/Institution-Glasgow_Caledonian_University-5a2d82?style=flat-square"></a>
  <a href="https://github.com/osamorju"><img alt="GitHub" src="https://img.shields.io/badge/GitHub-osamorju-181717?style=flat-square&logo=github&logoColor=white"></a>
</p>

**Jude Osamor** - PhD research, Department of Cybersecurity and Networks, Glasgow Caledonian University.
