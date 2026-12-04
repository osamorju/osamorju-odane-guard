# Odane Guard: Real-Time Phishing Email Detection Using XGBoost

<p align="center">

![PhD Thesis](https://img.shields.io/badge/PhD_Thesis-Glasgow_Caledonian_University-5a2d82) ![License](https://img.shields.io/badge/License-Apache_2.0-blue?logo=apache&logoColor=white) ![Last commit](https://img.shields.io/github/last-commit/osamorju/osamorju-odane-guard) ![Repo size](https://img.shields.io/github/repo-size/osamorju/osamorju-odane-guard)

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688?logo=fastapi&logoColor=white) ![XGBoost](https://img.shields.io/badge/XGBoost-2.0+-EB5424) ![scikit-learn](https://img.shields.io/badge/scikit--learn-1.4+-F7931E?logo=scikitlearn&logoColor=white) ![SHAP](https://img.shields.io/badge/SHAP-explainable_AI-8A2BE2) ![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)

![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black) ![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white) ![Vite](https://img.shields.io/badge/Vite-build-646CFF?logo=vite&logoColor=white) ![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3-06B6D4?logo=tailwindcss&logoColor=white) ![Chrome](https://img.shields.io/badge/Chrome-Manifest_V3_extension-4285F4?logo=googlechrome&logoColor=white) ![Outlook](https://img.shields.io/badge/Outlook-add--in-0078D4?logo=microsoftoutlook&logoColor=white)

![Detection](https://img.shields.io/badge/Detection-47_engineered_features-2ea44f) ![Model](https://img.shields.io/badge/Model-calibrated_XGBoost-2ea44f) ![Dataset](https://img.shields.io/badge/Dataset-14,039_emails-2ea44f)

</p>

Source code, dataset and analysis outputs for the PhD thesis *Real-Time Phishing Email Detection Using XGBoost Machine Learning Technique* by Jude Osamor (Glasgow Caledonian University).

## What is in this repository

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
| `dataset/emails.csv` | Full text of the 14,039 emails (subject, body, headers) from which `features_47.csv` was computed. Contains real message content | Section 4.1 |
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

## Data sources

`features_47.csv` was computed from:

- **Legitimate emails:** the `easy_ham_2` and `hard_ham` folders of the project dataset, containing SpamAssassin public-corpus messages and Enron corpus messages.
- **Phishing emails:** the `phishingMails` folder of the project dataset.

Exact duplicates were removed (SHA-256 of the message text) before features were computed.

## Reproducing the Chapter 4 figures

```
cd backend
pip install -r requirements.txt
python tools/build_47_from_notebook_sources.py --ham <easy_ham_2> <hard_ham> --phishing <phishingMails> --out data/
python ../thesis_figures_and_tables/regenerate_ch4_figures.py --features data/features_47.csv --out ../thesis_figures_and_tables/
```

Using the supplied `dataset/features_47.csv` directly skips the first step.

## Reproducing the SHAP analysis (Section 4.5)

```
pip install -r backend/requirements.txt shap
cd thesis_figures_and_tables/shap
python 1_train_from_features.py      # trains the four models on dataset/features_47.csv (seed 42)
python 2_shap_analysis.py            # writes shap_results.json
python 3_fig4_8_global_importance.py # Figure 4.8
python 4_fig4_9_local_examples.py    # Figures 4.9a-c
```

The committed `shap_results.json` and figures are the outputs reported in the thesis (base value 0.28 log-odds; 702 test emails; header-based features 52.5% of total mean |SHAP|).

## Running Odane Guard

- **Scanner with no installation:** open `tester/odane_guard_tester.html` in a browser.
- **Back-end:** see `backend/README.md` (`pip install -r requirements.txt`, `python train.py`, `uvicorn main:app`), or build the Docker image.
- **Front-end:** see `frontend/README.md`. To build the browser extension: `cd frontend/browser-extension && pnpm install && pnpm extension:build`, then load the `dist` folder in Chrome as an unpacked extension.

## Not included

| Item | Reason / where to find it |
|---|---|
| Complete raw email archive (`Tar_raw_emails_ham_phishing.zip`, about 37 MB: `easy_ham_2`, `hard_ham` and `phishingMails` folders) | Larger than is practical to commit here; available from the project's data folder on request |
| Trained model files (`*.ubj`, `*.joblib`, `*.pkl`) | Regenerated by `python backend/train.py` or `thesis_figures_and_tables/shap/1_train_from_features.py` |
| API keys and `.env` files | Configured locally through environment variables (see `backend/config.py`) |

Note: `dataset/emails.csv` and the raw messages contain real names, email addresses and message content from public corpora and the phishing collection.
