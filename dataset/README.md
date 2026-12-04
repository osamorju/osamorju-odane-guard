# Datasets

<p align="center">
  <img alt="Emails" src="https://img.shields.io/badge/Emails-14,039-2ea44f?style=flat-square">
  <img alt="Legitimate" src="https://img.shields.io/badge/Legitimate-5,866-2ea44f?style=flat-square">
  <img alt="Phishing" src="https://img.shields.io/badge/Phishing-8,173-d73a49?style=flat-square">
  <img alt="Features" src="https://img.shields.io/badge/Features-47-5a2d82?style=flat-square">
</p>

| File | Contents |
|---|---|
| `features_47.csv` | The 47 engineered features for each email, with `label` (1 = phishing), `year` and `source` |
| `feature_definitions_47.csv` | Name, category and definition of each feature (thesis Table 3.1) |
| `emails.csv` | Earlier spam/legitimate text dataset used in exploratory work: 5,728 emails (1,368 spam, 4,360 legitimate), columns `text` and `spam` |
| `mails_dataset.csv` | Earlier exploratory dataset from `notebooks/Phishing_mail.ipynb` |
| `raw/hard_ham.tar.bz2` | SpamAssassin public-corpus `hard_ham` messages |
| `build_report.md` | Counts, duplicates removed and header-feature check |
