# 47-feature dataset from the notebook's sources

Messages read: 5,896 legitimate, 8,212 phishing. Exact duplicates removed: 69.
Kept: 5,866 legitimate (1979-2002), 8,173 phishing (1980-2082).
Different emails with identical 47-feature vectors: 3,132.

## Same-period check of header features (mean per class)

| Feature | Legitimate | Phishing |
|---|---|---|
| spf_pass | 0.000 | 0.003 |
| dkim_pass | 0.000 | 0.000 |
| dmarc_pass | 0.000 | 0.000 |
| received_hops | 1.747 | 2.271 |
| has_x_mailer | 0.127 | 0.586 |
| has_return_path | 0.276 | 0.984 |
| reply_to_mismatch | 0.052 | 0.188 |

Features with a single value (carry no information): dkim_pass, dmarc_pass

Share only features_47.csv: it holds no email text, names or addresses. Keep dataset.csv private.