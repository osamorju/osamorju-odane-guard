<h1 align="center">Odane Guard</h1>

<p align="center"><b>Real-time phishing email detection using XGBoost</b><br>PhD research by Jude Osamor, Glasgow Caledonian University</p>

<p align="center">
  <img alt="PhD Thesis" src="https://img.shields.io/badge/PhD_Thesis-Glasgow_Caledonian_University-5a2d82?style=for-the-badge">
  <img alt="License" src="https://img.shields.io/badge/License-Apache_2.0-blue?style=for-the-badge&logo=apache&logoColor=white">
  <img alt="Last commit" src="https://img.shields.io/github/last-commit/osamorju/osamorju-odane-guard?style=for-the-badge">
  <img alt="Top language" src="https://img.shields.io/github/languages/top/osamorju/osamorju-odane-guard?style=for-the-badge">
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.110+-009688?style=for-the-badge&logo=fastapi&logoColor=white">
  <img alt="XGBoost" src="https://img.shields.io/badge/XGBoost-2.0+-EB5424?style=for-the-badge">
  <img alt="scikit-learn" src="https://img.shields.io/badge/scikit--learn-1.4+-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white">
  <img alt="SHAP" src="https://img.shields.io/badge/SHAP-explainable_AI-8A2BE2?style=for-the-badge">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-ready-2496ED?style=for-the-badge&logo=docker&logoColor=white">
</p>

<p align="center">
  <img alt="React" src="https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black">
  <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-5-3178C6?style=for-the-badge&logo=typescript&logoColor=white">
  <img alt="Vite" src="https://img.shields.io/badge/Vite-build-646CFF?style=for-the-badge&logo=vite&logoColor=white">
  <img alt="Tailwind CSS" src="https://img.shields.io/badge/Tailwind_CSS-3-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white">
  <img alt="Chrome" src="https://img.shields.io/badge/Chrome-Manifest_V3-4285F4?style=for-the-badge&logo=googlechrome&logoColor=white">
  <img alt="Outlook" src="https://img.shields.io/badge/Outlook-add--in-0078D4?style=for-the-badge&logo=microsoftoutlook&logoColor=white">
</p>

<p align="center">
  <img alt="Features" src="https://img.shields.io/badge/Features-47_engineered-2ea44f?style=for-the-badge">
  <img alt="Model" src="https://img.shields.io/badge/Model-calibrated_XGBoost-2ea44f?style=for-the-badge">
  <img alt="Dataset" src="https://img.shields.io/badge/Dataset-14,039_emails-2ea44f?style=for-the-badge">
</p>

<p align="center">
  <a href="#what-is-in-this-repository">Contents</a> &middot;
  <a href="#data-sources">Data</a> &middot;
  <a href="#reproducing-the-chapter-4-figures">Chapter 4 figures</a> &middot;
  <a href="#reproducing-the-shap-analysis-section-45">SHAP analysis</a> &middot;
  <a href="#running-odane-guard">Running</a> &middot;
  <a href="#author">Author</a>
</p>

---


Source code, dataset and analysis outputs for the PhD thesis *Real-Time Phishing Email Detection Using XGBoost Machine Learning Technique* by Jude Osamor (Glasgow Caledonian University).

## What is in this repository

<p align="center">
  <img alt="Back-end" src="https://img.shields.io/badge/Back--end-Python,_FastAPI-3776AB?style=flat-square&logo=python&logoColor=white">
  <img alt="Front-end" src="https://img.shields.io/badge/Front--end-React,_TypeScript,_Office.js-61DAFB?style=flat-square&logo=react&logoColor=black">
  <img alt="Notebooks" src="https://img.shields.io/badge/Notebooks-Jupyter-F37626?style=flat-square&logo=jupyter&logoColor=white">
  <img alt="Data" src="https://img.shields.io/badge/Data-CSV-2ea44f?style=flat-square">
</p>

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

<p align="center">
  <img alt="Legitimate" src="https://img.shields.io/badge/Legitimate-5,866_emails-2ea44f?style=flat-square">
  <img alt="Phishing" src="https://img.shields.io/badge/Phishing-8,173_emails-d73a49?style=flat-square">
  <img alt="Duplicates removed" src="https://img.shields.io/badge/Duplicates_removed-SHA--256-6a737d?style=flat-square">
</p>

`features_47.csv` was computed from:

- **Legitimate emails:** the `easy_ham_2` and `hard_ham` folders of the project dataset, containing SpamAssassin public-corpus messages and Enron corpus messages.
- **Phishing emails:** the `phishingMails` folder of the project dataset.

Exact duplicates were removed (SHA-256 of the message text) before features were computed.

## Reproducing the Chapter 4 figures

<p align="center">
  <img alt="pandas" src="https://img.shields.io/badge/pandas-data-150458?style=flat-square&logo=pandas&logoColor=white">
  <img alt="NumPy" src="https://img.shields.io/badge/NumPy-arrays-013243?style=flat-square&logo=numpy&logoColor=white">
  <img alt="Matplotlib" src="https://img.shields.io/badge/Matplotlib-figures-11557c?style=flat-square">
  <img alt="SciPy" src="https://img.shields.io/badge/SciPy-KS_test-8CAAE6?style=flat-square&logo=scipy&logoColor=white">
</p>

```
cd backend
pip install -r requirements.txt
python tools/build_47_from_notebook_sources.py --ham <easy_ham_2> <hard_ham> --phishing <phishingMails> --out data/
python ../thesis_figures_and_tables/regenerate_ch4_figures.py --features data/features_47.csv --out ../thesis_figures_and_tables/
```

Using the supplied `dataset/features_47.csv` directly skips the first step.

## Reproducing the SHAP analysis (Section 4.5)

<p align="center">
  <img alt="SHAP" src="https://img.shields.io/badge/SHAP-TreeExplainer-8A2BE2?style=flat-square">
  <img alt="Test set" src="https://img.shields.io/badge/Test_set-702_emails-6a737d?style=flat-square">
  <img alt="Seed" src="https://img.shields.io/badge/Seed-42-6a737d?style=flat-square">
</p>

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

<p align="center">
  <img alt="Uvicorn" src="https://img.shields.io/badge/Uvicorn-ASGI_server-499848?style=flat-square">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-image-2496ED?style=flat-square&logo=docker&logoColor=white">
  <img alt="Chrome" src="https://img.shields.io/badge/Chrome-extension-4285F4?style=flat-square&logo=googlechrome&logoColor=white">
  <img alt="Outlook" src="https://img.shields.io/badge/Outlook-add--in-0078D4?style=flat-square&logo=microsoftoutlook&logoColor=white">
</p>

- **Scanner with no installation:** open `tester/odane_guard_tester.html` in a browser.
- **Back-end:** see `backend/README.md` (`pip install -r requirements.txt`, `python train.py`, `uvicorn main:app`), or build the Docker image.
- **Front-end:** see `frontend/README.md`. To build the browser extension: `cd frontend/browser-extension && pnpm install && pnpm extension:build`, then load the `dist` folder in Chrome as an unpacked extension.

## Not included

<p align="center">
  <img alt="Secrets" src="https://img.shields.io/badge/Secrets-environment_variables_only-6a737d?style=flat-square">
  <img alt="Models" src="https://img.shields.io/badge/Models-rebuilt_by_train.py-6a737d?style=flat-square">
</p>

| Item | Reason / where to find it |
|---|---|
| Complete raw email archive (`Tar_raw_emails_ham_phishing.zip`, about 37 MB: `easy_ham_2`, `hard_ham` and `phishingMails` folders) | Larger than is practical to commit here; available from the project's data folder on request |
| Trained model files (`*.ubj`, `*.joblib`, `*.pkl`) | Regenerated by `python backend/train.py` or `thesis_figures_and_tables/shap/1_train_from_features.py` |
| API keys and `.env` files | Configured locally through environment variables (see `backend/config.py`) |

Note: `dataset/emails.csv` and the raw messages contain real names, email addresses and message content from public corpora and the phishing collection.

## Author

<p align="center">
  <img alt="Author" src="https://img.shields.io/badge/Author-Jude_Osamor-5a2d82?style=flat-square">
  <img alt="Institution" src="https://img.shields.io/badge/Institution-Glasgow_Caledonian_University-5a2d82?style=flat-square">
  <a href="https://github.com/osamorju"><img alt="GitHub" src="https://img.shields.io/badge/GitHub-osamorju-181717?style=flat-square&logo=github&logoColor=white"></a>
</p>

**Jude Osamor**, PhD research, Glasgow Caledonian University. Released under the Apache License 2.0 (see `LICENSE`).
