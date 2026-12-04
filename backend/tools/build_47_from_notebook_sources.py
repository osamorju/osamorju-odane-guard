"""
Compute the 47 features of Table 3.1 for the same raw emails that
Phishing_mail.ipynb used to build mails_dataset.csv (28 features):

  legitimate : SpamAssassin easy_ham_2.tar.bz2 and hard_ham.tar.bz2
  phishing   : the folder Tar/phishingMails/phishingMails

The 47 features cannot be derived from the 28 columns of mails_dataset.csv;
they are recomputed here from the raw messages, with the same extractor that
Odane Guard uses in production (models/feature_extractor.py).

Usage (from the backend folder):
  python tools/build_47_from_notebook_sources.py \
      --ham easy_ham_2.tar.bz2 hard_ham.tar.bz2 \
      --phishing Tar/phishingMails/phishingMails \
      --out data/

--ham / --phishing accept .tar.bz2 / .tar.gz / .tar archives, folders of
message files (any name, as in the SpamAssassin corpus), or .mbox files.

Writes to --out:
  features_47.csv   47 features + label (1 = phishing, 0 = legitimate) + year + source
                    - no email text, names or addresses
  dataset.csv       raw_email,label - contains email text, keep private; for train.py
  build_report.md   counts, duplicates removed, date ranges and a same-period check
"""
from __future__ import annotations

import argparse
import hashlib
import io
import mailbox
import sys
import tarfile
from email.utils import parsedate_to_datetime
from email import message_from_string
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from models.feature_extractor import EmailFeatureExtractor  # noqa: E402

FEATURE_ORDER = ['spf_pass', 'dkim_pass', 'dmarc_pass', 'reply_to_mismatch', 'sender_free_provider', 'sender_domain_length', 'sender_domain_entropy', 'sender_domain_digits', 'received_hops', 'has_x_mailer', 'has_display_name', 'has_return_path', 'body_length', 'subject_length', 'word_count', 'has_html', 'html_tag_density', 'urgency_keyword_count', 'account_term_count', 'currency_mentions', 'attachment_mentioned', 'exclamation_count', 'question_count', 'url_count', 'unique_domain_count', 'avg_url_length', 'max_url_length', 'ip_based_url_count', 'suspicious_tld_count', 'url_at_symbol_count', 'https_url_count', 'http_url_count', 'avg_domain_entropy', 'url_special_char_density', 'url_shortener_count', 'url_dense_flag', 'max_subdomain_depth', 'readability_score', 'type_token_ratio', 'avg_word_length', 'sentence_count', 'caps_word_ratio', 'first_person_pronoun_count', 'second_person_pronoun_count', 'long_token_density', 'body_entropy', 'negative_sentiment_term_count']  # order of odane_guard_47_features.csv (Table 3.1)

SKIP_NAMES = {"cmds", ".DS_Store"}          # SpamAssassin archives contain a 'cmds' index file


def _decode(b: bytes) -> str:
    # same decoding as the notebook's load_mails(): UTF-8, errors ignored
    return b.decode("utf-8", errors="ignore").replace("\r\n", "\n")


def read_source(src: str) -> list[tuple[str, str]]:
    """Return (origin, text) for every message in an archive, folder or mbox."""
    p = Path(src)
    out = []
    if p.is_file() and any(str(p).endswith(s) for s in (".tar.bz2", ".tar.gz", ".tgz", ".tar")):
        with tarfile.open(p) as tar:
            for m in tar.getmembers():
                if m.isfile() and Path(m.name).name not in SKIP_NAMES:
                    out.append((f"{p.name}:{m.name}", _decode(tar.extractfile(m).read())))
    elif p.is_file() and p.suffix.lower() == ".mbox":
        for i, m in enumerate(mailbox.mbox(str(p))):
            out.append((f"{p.name}#{i}", _decode(m.as_bytes())))
    elif p.is_dir():
        for f in sorted(p.rglob("*")):
            if f.is_file() and f.name not in SKIP_NAMES:
                if f.suffix.lower() == ".mbox":
                    out.extend(read_source(str(f)))
                else:
                    out.append((str(f.relative_to(p)), _decode(f.read_bytes())))
    else:
        sys.exit(f"Cannot read {src}: expected a .tar.bz2/.tar.gz archive, a folder or an .mbox file")
    return out


def year_of(text: str):
    try:
        return parsedate_to_datetime(message_from_string(text.split("\n\n", 1)[0] + "\n\n").get("Date")).year
    except Exception:
        return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ham", nargs="+", required=True)
    ap.add_argument("--phishing", nargs="+", required=True)
    ap.add_argument("--out", default="data")
    a = ap.parse_args(argv)

    msgs = []
    for src in a.ham:
        msgs += [(Path(src).name, t, 0) for _, t in read_source(src)]
    for src in a.phishing:
        msgs += [(Path(src).name, t, 1) for _, t in read_source(src)]
    n_read = {0: sum(1 for m in msgs if m[2] == 0), 1: sum(1 for m in msgs if m[2] == 1)}

    # duplicates: the notebook removed exact duplicate files (list(set(...))); here identical
    # messages are removed before splitting, so no email can appear in both training and test sets
    seen, rows, dropped = set(), [], 0
    for origin, text, label in msgs:
        key = hashlib.sha256(text.encode("utf-8", "ignore")).hexdigest()
        if key in seen:
            dropped += 1
            continue
        seen.add(key)
        rows.append((origin, text, label))

    ex = EmailFeatureExtractor()
    feats, names = [], None
    for _, text, _ in rows:
        v, names = ex.extract(text)
        feats.append(v)
    F = pd.DataFrame(np.vstack(feats), columns=names)
    names = FEATURE_ORDER
    F = F[names]
    F["label"] = [r[2] for r in rows]
    F["year"] = [year_of(r[1]) for r in rows]
    F["source"] = [r[0] for r in rows]

    # identical feature vectors from different messages are kept (they are different emails),
    # but reported, because they behave like duplicates in a train/test split
    same_vec = int(F[names + ["label"]].duplicated().sum())

    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    F.to_csv(out / "features_47.csv", index=False)
    pd.DataFrame({"raw_email": [r[1] for r in rows], "label": [r[2] for r in rows]}).to_csv(out / "dataset.csv", index=False)

    def yrs(lbl):
        y = F.loc[F.label == lbl, "year"].dropna()
        return f"{int(y.min())}-{int(y.max())}" if len(y) else "unknown"
    lines = ["# 47-feature dataset from the notebook's sources", "",
             f"Messages read: {n_read[0]:,} legitimate, {n_read[1]:,} phishing. Exact duplicates removed: {dropped:,}.",
             f"Kept: {int((F.label == 0).sum()):,} legitimate ({yrs(0)}), {int((F.label == 1).sum()):,} phishing ({yrs(1)}).",
             f"Different emails with identical 47-feature vectors: {same_vec:,}.", "",
             "## Same-period check of header features (mean per class)", "",
             "| Feature | Legitimate | Phishing |", "|---|---|---|"]
    for c in ["spf_pass", "dkim_pass", "dmarc_pass", "received_hops", "has_x_mailer", "has_return_path", "reply_to_mismatch"]:
        lines.append(f"| {c} | {F.loc[F.label == 0, c].mean():.3f} | {F.loc[F.label == 1, c].mean():.3f} |")
    const = [c for c in names if F[c].nunique() <= 1]
    lines += ["", f"Features with a single value (carry no information): {', '.join(const) if const else 'none'}", ""]
    gaps = [c for c in ("spf_pass", "dkim_pass", "dmarc_pass")
            if abs(F.loc[F.label == 0, c].mean() - F.loc[F.label == 1, c].mean()) > 0.2]
    if gaps:
        lines += ["## Warning", "",
                  f"The classes differ strongly on {', '.join(gaps)}. If the two classes come from different years, "
                  "these differences reflect when the emails were sent (SPF, DKIM and DMARC were introduced in 2003-2012), "
                  "not whether they are phishing. Report this, or train with those features excluded as a check.", ""]
    lines.append("Share only features_47.csv: it holds no email text, names or addresses. Keep dataset.csv private.")
    (out / "build_report.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
