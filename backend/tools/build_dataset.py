"""
Build the Odane Guard training dataset from legitimate emails exported from
mailboxes and the public phishing_pot corpus, keeping both classes in the
same period so that the header features (SPF, DKIM, DMARC, routing) reflect
phishing and not the age of the emails.

    python tools/build_dataset.py --legit exports/ --phishing phishing_pot/email \
        --since 2020-01-01 [--max-per-class 15000] [--out data/]

--legit     folder(s) of legitimate RECEIVED mail: .eml files, .mbox files
            (Gmail / Google Takeout, Thunderbird), or .msg files (Outlook; needs
            `pip install extract-msg`). Export Inbox and archive folders only:
            not Sent Items (sent mail carries no Authentication-Results header,
            which would create a false difference) and not Junk/Spam.
--phishing  folder of phishing .eml files, e.g. the email/ folder of
            https://github.com/rf-peixoto/phishing_pot (CC BY-NC 4.0; cite it).
--since     drop emails of either class dated before this day.

Writes to --out:
  dataset.csv        raw_email,label   (CONTAINS EMAIL TEXT - keep it private; used by train.py)
  features_47.csv    the 47 features of Table 3.1 + label + year (no text, names or addresses)
  build_report.md    counts, date ranges, and a same-period check of the header features
Raw email text never leaves this computer unless you send dataset.csv yourself.
"""
from __future__ import annotations

import argparse
import hashlib
import mailbox
import random
import sys
from email import policy
from email.parser import BytesParser
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from models.feature_extractor import EmailFeatureExtractor  # noqa: E402

HEADER_CHECKS = ["spf_pass", "dkim_pass", "dmarc_pass", "received_hops", "has_x_mailer", "has_return_path"]


def _msg_to_raw(path: Path) -> list[bytes]:
    try:
        import extract_msg  # optional dependency
    except ImportError:
        sys.exit("Reading Outlook .msg files needs:  pip install extract-msg")
    m = extract_msg.Message(str(path))
    hdr = m.header.as_string() if m.header is not None else ""
    body = m.htmlBody.decode("utf-8", "ignore") if isinstance(m.htmlBody, bytes) else (m.body or "")
    return [(hdr.rstrip("\n") + "\n\n" + body).encode("utf-8", "ignore")]


def read_messages(paths: list[str]) -> list[bytes]:
    out = []
    for root in paths:
        for p in sorted(Path(root).rglob("*")):
            if not p.is_file():
                continue
            suf = p.suffix.lower()
            if suf in (".eml", ".txt", ""):
                out.append(p.read_bytes())
            elif suf == ".mbox":
                for m in mailbox.mbox(str(p)):
                    out.append(m.as_bytes())
            elif suf == ".msg":
                out.extend(_msg_to_raw(p))
    return out


def date_of(raw: bytes):
    try:
        msg = BytesParser(policy=policy.compat32).parsebytes(raw, headersonly=True)
        d = parsedate_to_datetime(msg.get("Date"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def to_text(raw: bytes) -> str:
    return raw.decode("utf-8", "replace").replace("\r\n", "\n")


def body_key(text: str) -> str:
    body = text.split("\n\n", 1)[-1]
    return hashlib.sha256(" ".join(body.split()).lower().encode("utf-8", "ignore")).hexdigest()


def prepare(raws: list[bytes], label: int, since, seen: set) -> list[dict]:
    rows = []
    for raw in raws:
        d = date_of(raw)
        if since and (d is None or d < since):
            continue
        text = to_text(raw)
        k = body_key(text)
        if k in seen:
            continue                      # duplicate message (forwards, list copies, resends)
        seen.add(k)
        rows.append({"raw_email": text, "label": label, "date": d})
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--legit", nargs="+", required=True)
    ap.add_argument("--phishing", nargs="+", required=True)
    ap.add_argument("--since", default="2020-01-01")
    ap.add_argument("--max-per-class", type=int, default=0, help="cap each class (0 = no cap)")
    ap.add_argument("--balance", action="store_true", help="sample the larger class down to the smaller")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default="data")
    a = ap.parse_args(argv)

    since = datetime.fromisoformat(a.since).replace(tzinfo=timezone.utc) if a.since else None
    seen: set = set()
    legit = prepare(read_messages(a.legit), 0, since, seen)
    phish = prepare(read_messages(a.phishing), 1, since, seen)
    rng = random.Random(a.seed)
    if a.balance:
        n = min(len(legit), len(phish)); legit = rng.sample(legit, n); phish = rng.sample(phish, n)
    if a.max_per_class:
        legit = rng.sample(legit, min(len(legit), a.max_per_class))
        phish = rng.sample(phish, min(len(phish), a.max_per_class))
    rows = legit + phish
    rng.shuffle(rows)
    if not legit or not phish:
        sys.exit(f"Need both classes after filtering: {len(legit)} legitimate, {len(phish)} phishing.")

    ex = EmailFeatureExtractor()
    feats, names = [], None
    for r in rows:
        v, names = ex.extract(r["raw_email"])
        feats.append(v)
    F = pd.DataFrame(np.vstack(feats), columns=names)
    F["label"] = [r["label"] for r in rows]
    F["year"] = [r["date"].year if r["date"] else None for r in rows]

    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"raw_email": [r["raw_email"] for r in rows], "label": [r["label"] for r in rows]}).to_csv(out / "dataset.csv", index=False)
    F.to_csv(out / "features_47.csv", index=False)

    # ── report, including the same-period check ───────────────────────────────
    def yr(rs):
        ys = [r["date"].year for r in rs if r["date"]]
        return f"{min(ys)}-{max(ys)}" if ys else "unknown"
    lines = ["# Dataset build report", "",
             f"Legitimate: {len(legit):,} emails ({yr(legit)}); phishing: {len(phish):,} emails ({yr(phish)}); "
             f"duplicates removed and emails before {a.since} dropped.", "",
             "## Same-period check of header features (mean per class)", "",
             "| Feature | Legitimate | Phishing |", "|---|---|---|"]
    warn = []
    for c in HEADER_CHECKS:
        l_, p_ = F.loc[F.label == 0, c].mean(), F.loc[F.label == 1, c].mean()
        lines.append(f"| {c} | {l_:.3f} | {p_:.3f} |")
    for c in ("spf_pass", "dkim_pass", "dmarc_pass"):
        if F.loc[F.label == 0, c].mean() < 0.2:
            warn.append(f"{c}: under 20% of legitimate emails pass. Check that the legitimate export is received mail "
                        "with its Authentication-Results headers intact (Outlook: export from the server mailbox, not Sent Items).")
    const = [c for c in names if F[c].nunique() <= 1]
    lines += ["", f"Features with a single value (carry no information): {', '.join(const) if const else 'none'}"]
    if warn:
        lines += ["", "## Warnings", ""] + [f"- {w}" for w in warn]
    lines += ["", "Share only features_47.csv: it holds no email text, names or addresses. Keep dataset.csv private."]
    (out / "build_report.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
