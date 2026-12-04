"""
Odane Guard performance benchmark - produces the measured figures for Chapter 5
(Sections 5.1.2, 5.2.1, 5.5.2-5.5.4) from the trained models on this machine.

    python tools/benchmark.py --dataset data/emails.csv [--n 2000] [--workers 4]

Measures, per email (median / 95th / 99th percentile, ms):
  * email parsing         - RFC 5322 / MIME parsing (Python email package)
  * content cleaning      - subject/body decoding, HTML tag removal, whitespace
  * feature extraction    - the 47 features of Table 3.1 (includes parsing and cleaning)
  * model prediction      - scaler + XGBoost margin + Platt calibration
  * reference models      - Random Forest, Logistic Regression, Decision Tree (advisory)
  * SHAP explanation      - TreeExplainer values for the email
  * API end-to-end        - POST /api/v1/scan through the FastAPI application
and also:
  * model file size and load time: native XGBoost format vs pickle
  * XGBoost latency with 1 thread vs the configured threads
  * LRU cache: latency of a repeated email (cache hit) vs first scoring (miss)
  * throughput: emails per hour for 1 process and for N worker processes
  * memory: resident memory of a process with all models loaded

Results: reports/benchmark.json and reports/benchmark.md (Chapter 5 tables).
Run it on the hardware you report in the thesis; the machine description is
written into the output.
"""
from __future__ import annotations

import argparse
import json
import os
import pickle
import platform
import resource
import statistics
import sys
import tempfile
import time
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import XGBOOST_PATH, REPORT_DIR, XGBOOST_PARAMS  # noqa: E402


def pct(xs, q):
    return float(np.percentile(np.asarray(xs, float), q)) if xs else float("nan")


def summary(xs):
    return {"median": pct(xs, 50), "p95": pct(xs, 95), "p99": pct(xs, 99), "mean": float(np.mean(xs)) if xs else float("nan"), "n": len(xs)}


def load_emails(path: str, n: int) -> list[str]:
    import pandas as pd
    from models.trainer import OdaneGuardTrainer
    df = pd.read_csv(path)
    if "raw_email" in df.columns:
        emails = df["raw_email"].astype(str).tolist()
    else:
        emails = [OdaneGuardTrainer._compose(r) if hasattr(OdaneGuardTrainer, "_compose") else
                  f"From: {r.get('sender', '')}\nSubject: {r.get('subject', '')}\n\n{r.get('body', '')}"
                  for r in df.to_dict("records")]
    emails = list(dict.fromkeys(emails))                 # distinct emails only
    rng = np.random.default_rng(42)
    idx = rng.permutation(len(emails))[:n]
    return [emails[i] for i in idx]


def rss_mb() -> float:
    r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return r / 1024 if sys.platform != "darwin" else r / (1024 * 1024)


def _worker(args):
    emails, = args
    from models.predictor import OdaneGuardPredictor
    p = OdaneGuardPredictor.from_disk()
    t0 = time.perf_counter()
    for e in emails:
        p.predict(e, include_shap=False, use_cache=False)
    return len(emails), time.perf_counter() - t0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dataset", required=True, help="CSV with raw_email (or subject, body, sender) column(s)")
    ap.add_argument("--n", type=int, default=2000, help="emails to time (default 2000)")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 1, help="processes for the throughput test")
    a = ap.parse_args(argv)

    from models.predictor import OdaneGuardPredictor
    from xgboost import XGBClassifier

    emails = load_emails(a.dataset, a.n)
    out = {"machine": {"platform": platform.platform(), "processor": platform.processor() or platform.machine(),
                       "cpu_count": os.cpu_count(), "python": platform.python_version()},
           "emails_timed": len(emails)}

    # ── model loading: native format vs pickle ──────────────────────────────
    t = time.perf_counter(); xgb = XGBClassifier(); xgb.load_model(str(XGBOOST_PATH)); native_load = time.perf_counter() - t
    with tempfile.TemporaryDirectory() as td:
        pk = Path(td) / "xgb.pkl"
        pk.write_bytes(pickle.dumps(xgb))
        t = time.perf_counter(); pickle.loads(pk.read_bytes()); pickle_load = time.perf_counter() - t
        pickle_mb = pk.stat().st_size / 1e6
    out["model_file"] = {"native_mb": Path(XGBOOST_PATH).stat().st_size / 1e6, "native_load_s": native_load,
                         "pickle_mb": pickle_mb, "pickle_load_s": pickle_load}

    t = time.perf_counter(); pred = OdaneGuardPredictor.from_disk(); out["service_start_s"] = time.perf_counter() - t
    out["memory_rss_mb_models_loaded"] = rss_mb()
    ex = pred.extractor

    # ── per-stage latency ───────────────────────────────────────────────────
    parse, clean, feat, model, refm, shap_t, total = [], [], [], [], [], [], []
    for e in emails:
        t0 = time.perf_counter(); msg = ex._parse_email(e)
        t1 = time.perf_counter(); ex._get_subject(msg); ex._get_body(msg)
        t2 = time.perf_counter()
        parse.append((t1 - t0) * 1000); clean.append((t2 - t1) * 1000)
        r = pred.predict(e, include_shap=True, use_cache=False)
        feat.append(r.feature_ms); model.append(r.model_ms); total.append(r.inference_time_ms)
        # reference models and SHAP, timed separately on the same scaled vector
        Xs = pred.scaler.transform(np.asarray([r.feature_vector], float))
        t3 = time.perf_counter(); [m.predict_proba(Xs) for m in pred.reference.values()]; t4 = time.perf_counter()
        if pred._explainer is not None:
            pred._explainer.shap_values(Xs)
        t5 = time.perf_counter()
        refm.append((t4 - t3) * 1000); shap_t.append((t5 - t4) * 1000)
    out["latency_ms"] = {"email_parsing": summary(parse), "content_cleaning": summary(clean),
                         "feature_extraction_incl_parsing_cleaning": summary(feat),
                         "model_prediction": summary(model), "reference_models": summary(refm),
                         "shap_explanation": summary(shap_t), "total_in_service": summary(total)}

    # ── XGBoost threads: 1 vs configured ─────────────────────────────────────
    Xall = pred.scaler.transform(np.vstack([np.asarray(ex.extract(e)[0], float) for e in emails[:500]]))
    thr = {}
    for nt in sorted({1, XGBOOST_PARAMS.get("n_jobs", 4)}):
        pred.xgb.set_params(n_jobs=nt)
        ts = []
        for row in Xall:
            t = time.perf_counter(); pred.xgb.predict(row.reshape(1, -1), output_margin=True); ts.append((time.perf_counter() - t) * 1000)
        thr[f"{nt}_threads"] = summary(ts)
    pred.xgb.set_params(n_jobs=XGBOOST_PARAMS.get("n_jobs", 4))
    out["xgboost_threads_ms"] = thr

    # ── cache: miss vs hit ──────────────────────────────────────────────────
    miss, hit = [], []
    for e in emails[:500]:
        pred.cache.d.clear() if hasattr(pred.cache, "d") else None
        miss.append(pred.predict(e, include_shap=True).inference_time_ms)
        hit.append(pred.predict(e, include_shap=True).inference_time_ms)
    out["cache_ms"] = {"miss": summary(miss), "hit": summary(hit)}

    # ── API end-to-end (in-process FastAPI client) ──────────────────────────
    try:
        from fastapi.testclient import TestClient
        import logging; logging.disable(logging.INFO)
        import main as app_main
        api = []
        with TestClient(app_main.app) as c:
            for i, e in enumerate(emails[:300]):
                # a unique, unused header makes every request a cache miss without changing any feature
                e = f"X-Benchmark-Id: {i}-{time.time_ns()}\n" + e
                t = time.perf_counter()
                c.post("/api/v1/scan", json={"raw_email": e, "include_shap": True})
                api.append((time.perf_counter() - t) * 1000)
        out["latency_ms"]["api_end_to_end"] = summary(api)
    except Exception as err:  # httpx missing etc.
        out["latency_ms"]["api_end_to_end"] = {"error": str(err)}

    # ── throughput: 1 process and N processes ───────────────────────────────
    tp = {}
    for w in sorted({1, a.workers}):
        chunks = [emails[i::w] for i in range(w)]
        t = time.perf_counter()
        # 'spawn': forking after XGBoost/OpenMP threads have started can deadlock
        with ProcessPoolExecutor(max_workers=w, mp_context=mp.get_context("spawn")) as pool:
            res = list(pool.map(_worker, [(c,) for c in chunks]))
        # processing time excludes the per-process model load: use the slowest worker's scoring time
        busy = max(s for _, s in res)
        done = sum(k for k, _ in res)
        tp[f"{w}_process"] = {"emails": done, "seconds": busy, "emails_per_second": done / busy,
                              "emails_per_hour": done / busy * 3600, "wall_seconds_incl_startup": time.perf_counter() - t}
    out["throughput"] = tp

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (REPORT_DIR / "benchmark.json").write_text(json.dumps(out, indent=2))
    (REPORT_DIR / "benchmark.md").write_text(render_md(out))
    print(render_md(out))


def render_md(o: dict) -> str:
    L = o["latency_ms"]
    f = lambda v: f"{v:.2f}" if isinstance(v, float) and v < 10 else (f"{v:.1f}" if isinstance(v, float) else str(v))
    rows = [("Email parsing", "email_parsing"), ("Content cleaning", "content_cleaning"),
            ("Feature extraction (47 features, incl. parsing and cleaning)", "feature_extraction_incl_parsing_cleaning"),
            ("Model prediction (XGBoost + Platt calibration)", "model_prediction"),
            ("Reference models (advisory)", "reference_models"), ("SHAP explanation", "shap_explanation"),
            ("Total in service", "total_in_service"), ("API end-to-end (POST /api/v1/scan)", "api_end_to_end")]
    tot = L["total_in_service"]["median"]
    s = [f"# Odane Guard benchmark\n\nMachine: {o['machine']['processor']}, {o['machine']['cpu_count']} logical CPUs, "
         f"{o['machine']['platform']}, Python {o['machine']['python']}. Emails timed: {o['emails_timed']}.\n",
         "## Table 5.3 - Response time by processing stage (ms)\n",
         "| Stage | Median | 95th %ile | 99th %ile | % of median total |", "|---|---|---|---|---|"]
    for name, k in rows:
        v = L.get(k, {})
        if "median" not in v:
            s.append(f"| {name} | n/a | | | |"); continue
        share = f"{100 * v['median'] / tot:.1f}%" if k not in ("total_in_service", "api_end_to_end", "email_parsing", "content_cleaning") else ""
        s.append(f"| {name} | {f(v['median'])} | {f(v['p95'])} | {f(v['p99'])} | {share} |")
    m = o["model_file"]
    s += ["", "## Section 5.2.1 - Model file and loading",
          f"- Native XGBoost format: {m['native_mb']:.2f} MB, load {m['native_load_s']:.3f} s",
          f"- Pickle: {m['pickle_mb']:.2f} MB, load {m['pickle_load_s']:.3f} s",
          f"- Service start-up incl. warm-up: {o['service_start_s']:.2f} s"]
    s += ["", "## XGBoost inference threads (ms, median / p95)"]
    for k, v in o["xgboost_threads_ms"].items():
        s.append(f"- {k.replace('_', ' ')}: {f(v['median'])} / {f(v['p95'])}")
    c = o["cache_ms"]
    s += ["", "## LRU cache (ms, median)", f"- first scoring (miss): {f(c['miss']['median'])}",
          f"- repeated email (hit): {f(c['hit']['median'])} ({100 * (1 - c['hit']['median'] / c['miss']['median']):.1f}% lower)"]
    s += ["", "## Section 5.5.3 - Throughput (scoring without SHAP)"]
    for k, v in o["throughput"].items():
        s.append(f"- {k.replace('_', ' ')}: {v['emails_per_second']:.1f} emails/s = {v['emails_per_hour']:,.0f} emails/hour")
    s += ["", "## Section 5.5.4 - Memory", f"- Resident memory with all models loaded: {o['memory_rss_mb_models_loaded']:.0f} MB", ""]
    return "\n".join(s)


if __name__ == "__main__":
    main()
