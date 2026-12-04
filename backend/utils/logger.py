"""
Odane Guard - Audit Log and Monitoring Metrics (thesis Sections 5.1.4, 5.4.1, 5.4.3)

Thread-safe audit trail for every prediction, analyst feedback, live metrics for
the dashboard (totals, latency, severity distribution, hourly volume, cache hit
rate, model agreement) and SIEM export in CSV and Common Event Format (CEF).
"""

import csv
import io
import json
import logging
import threading
from collections import deque, Counter
from datetime import datetime, timezone, timedelta
from typing import Optional

from config import LOG_DIR, MODEL_VERSION
from models.predictor import ClassificationResult

log = logging.getLogger("odane_guard.logger")


class PredictionLogger:

    def __init__(self, max_records: int = 10_000, persist: bool = True):
        self._store: dict[str, dict] = {}
        self._recent: deque = deque(maxlen=max_records)
        self._lock = threading.Lock()
        self._persist = persist
        if persist:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            self._log_file = LOG_DIR / f"odane_guard_{ts}.jsonl"
            log.info(f"Audit log -> {self._log_file}")

    # ---------------------------------------------------------------- logging
    def log_prediction(self, prediction_id: str, result: ClassificationResult, meta: Optional[dict] = None) -> dict:
        rec = {
            "prediction_id": prediction_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "sender": (meta or {}).get("sender", ""),
            "subject": (meta or {}).get("subject", ""),
            "source": (meta or {}).get("source", "api"),
            **{k: v for k, v in result.to_dict().items()},
            "feedback": None,
        }
        with self._lock:
            if len(self._store) >= self._recent.maxlen and self._recent:
                self._store.pop(self._recent[-1], None)
            self._store[prediction_id] = rec
            self._recent.appendleft(prediction_id)
        if self._persist:
            self._write_line(rec)
        return rec

    def record_feedback(self, prediction_id: str, true_label: str, note: Optional[str] = None) -> bool:
        with self._lock:
            if prediction_id not in self._store:
                return False
            self._store[prediction_id]["feedback"] = {
                "true_label": true_label, "note": note,
                "recorded_at": datetime.now(timezone.utc).isoformat()}
            rec = self._store[prediction_id]
        if self._persist:
            self._write_line(rec)
        return True

    def get_record(self, prediction_id: str) -> Optional[dict]:
        with self._lock:
            return self._store.get(prediction_id)

    def get_recent(self, n: int = 100, label: str = "", severity: str = "", search: str = "") -> list[dict]:
        with self._lock:
            recs = [self._store[i] for i in self._recent if i in self._store]
        out = []
        for r in recs:
            if label and r["label"] != label:
                continue
            if severity and r["severity"] != severity:
                continue
            if search and search.lower() not in (r.get("sender", "") + " " + r.get("subject", "")).lower():
                continue
            out.append(r)
            if len(out) >= n:
                break
        return out

    # ---------------------------------------------------------------- metrics
    def get_stats(self) -> dict:
        with self._lock:
            recs = list(self._store.values())
        n = len(recs)
        ph = sum(1 for r in recs if r["label"] == "PHISHING")
        now = datetime.now(timezone.utc)
        hourly = []
        for h in range(23, -1, -1):
            start = (now - timedelta(hours=h)).replace(minute=0, second=0, microsecond=0)
            end = start + timedelta(hours=1)
            sel = [r for r in recs if start <= datetime.fromisoformat(r["timestamp"]) < end]
            hourly.append({"hour": start.strftime("%H:00"),
                           "phishing": sum(1 for r in sel if r["label"] == "PHISHING"),
                           "legitimate": sum(1 for r in sel if r["label"] == "LEGITIMATE")})
        fb = [r for r in recs if r.get("feedback")]
        wrong = sum(1 for r in fb if r["feedback"]["true_label"] != r["label"])
        return {
            "total": n, "phishing": ph, "legitimate": n - ph,
            "phishing_rate": round(ph / max(1, n), 4),
            "avg_inference_ms": round(sum(r["inference_time_ms"] for r in recs) / max(1, n), 3),
            "avg_model_ms": round(sum(r["model_ms"] for r in recs) / max(1, n), 3),
            "high_confidence_rate": round(sum(1 for r in recs if r["confidence"] == "HIGH") / max(1, n), 4),
            "severity_distribution": dict(Counter(r["severity"] for r in recs)),
            "action_distribution": dict(Counter(r["action"] for r in recs)),
            "all_models_agree_rate": round(sum(1 for r in recs if r["models_agreeing"] == 4) / max(1, n), 4),
            "cache_hit_rate": round(sum(1 for r in recs if r.get("cache_hit")) / max(1, n), 4),
            "feedback_corrections": len(fb), "feedback_disagreements": wrong,
            "hourly_volume": hourly,
        }

    # ---------------------------------------------------------------- SIEM export
    EXPORT_FIELDS = ["prediction_id", "timestamp", "sender", "subject", "label", "phishing_prob",
                     "confidence", "severity", "action", "models_agreeing", "inference_time_ms",
                     "model_version", "feature_checksum"]

    def export_csv(self) -> str:
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=self.EXPORT_FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in self.get_recent(n=10_000):
            w.writerow(r)
        return buf.getvalue()

    def export_cef(self) -> str:
        sev_map = {"CRITICAL": 10, "HIGH": 8, "MEDIUM": 5, "LOW": 3, "INFORMATIONAL": 1}
        esc = lambda s: str(s).replace("\\", "\\\\").replace("=", "\\=").replace("|", "\\|").replace("\n", " ")
        lines = []
        for r in self.get_recent(n=10_000):
            lines.append(
                f"CEF:0|Cyberodane|Odane Guard|{MODEL_VERSION}|{r['label']}|Phishing classification|"
                f"{sev_map.get(r['severity'], 1)}|rt={esc(r['timestamp'])} suser={esc(r.get('sender', ''))} "
                f"msg={esc(r.get('subject', ''))} cs1Label=probability cs1={r['phishing_prob']} "
                f"cs2Label=action cs2={r['action']} externalId={r['prediction_id']}")
        return "\n".join(lines) + ("\n" if lines else "")

    def _write_line(self, record: dict) -> None:
        try:
            with open(self._log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(record, default=str) + "\n")
        except Exception as e:
            log.error(f"Failed to write audit log: {e}")
