"""
Odane Guard - API routes

Core endpoints (thesis Table 5.1):
  POST /api/v1/classify            submit an email; returns a task_id immediately
  GET  /api/v1/result/{task_id}    retrieve the classification result
  POST /api/v1/bulk                submit up to 100 emails; returns task_ids
  GET  /api/v1/domain/{domain}     domain / URL reputation and network context
  GET  /api/v1/health              system health and service status

Synchronous and monitoring endpoints used by the Outlook add-in, the dashboard
and the live tester:
  POST /api/v1/scan                classify and return the result in one call
  POST /api/v1/scan/batch          synchronous batch
  GET  /api/v1/url?u=<url>         same as /domain, for full URLs
  GET  /api/v1/metrics             live monitoring metrics
  GET  /api/v1/detections          recent detections (filterable)
  POST /api/v1/feedback            analyst correction
  GET  /api/v1/features/{id}       stored SHAP explanation for a past prediction
  GET  /api/v1/models/evaluation   Chapter 4 evaluation report written by training
  GET  /api/v1/export/csv | /export/cef    SIEM export
"""

from __future__ import annotations

import asyncio
import json
import time
import uuid
import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, status
from fastapi.responses import PlainTextResponse

from config import MODEL_VERSION, REPORT_DIR, JWT_PUBLIC_KEY, JWT_ALGORITHM
from api.schemas import (EmailScanRequest, BatchScanRequest, FeedbackRequest, ScanResponse,
                         BatchScanResponse, TaskAccepted, BulkAccepted, ReferenceScores, SHAPFeature)
from models.predictor import OdaneGuardPredictor, ClassificationResult
from models import url_analyser
from utils.logger import PredictionLogger

log = logging.getLogger("odane_guard.routes")

_predictor: Optional[OdaneGuardPredictor] = None
_audit_log: Optional[PredictionLogger] = None
_start_time: float = time.time()
_tasks: dict[str, dict] = {}


# ---------------------------------------------------------------- dependencies
def require_auth(request: Request) -> None:
    """RS256 JWT bearer authentication (Section 5.1.4); active only when a key is configured."""
    if not JWT_PUBLIC_KEY:
        return
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing bearer token")
    try:
        import jwt
        jwt.decode(auth[7:], JWT_PUBLIC_KEY, algorithms=[JWT_ALGORITHM])
    except Exception as e:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, f"Invalid token: {e}")


router = APIRouter(prefix="/api/v1", tags=["Odane Guard"], dependencies=[Depends(require_auth)])
public_router = APIRouter(prefix="/api/v1", tags=["Health"])


def get_predictor() -> OdaneGuardPredictor:
    if _predictor is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE,
                            "Models not loaded. Train first: python train.py --dataset data/emails.csv")
    return _predictor


def get_logger() -> PredictionLogger:
    if _audit_log is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Logger not initialised.")
    return _audit_log


# ---------------------------------------------------------------- helpers
def build_raw_email(req: EmailScanRequest) -> str:
    if req.raw_email:
        return req.raw_email
    head = (req.headers or "").strip("\r\n")
    lines = []
    if head:
        lines.append(head)
        if req.sender and "\nfrom:" not in ("\n" + head.lower()):
            lines.append(f"From: {req.sender}")
        if req.subject and "\nsubject:" not in ("\n" + head.lower()):
            lines.append(f"Subject: {req.subject}")
    else:
        if req.sender:
            lines.append(f"From: {req.sender}")
        if req.subject:
            lines.append(f"Subject: {req.subject}")
    return "\n".join(lines) + "\n\n" + (req.body or "")


def to_response(r: ClassificationResult, pid: str, include_features: bool = True) -> ScanResponse:
    return ScanResponse(
        prediction_id=pid, label=r.label, phishing_prob=r.phishing_prob, threshold=r.threshold,
        confidence=r.confidence, severity=r.severity, action=r.action,
        xgboost_score=r.xgboost_score, xgboost_raw_score=r.xgboost_raw_score,
        reference_scores=ReferenceScores(**r.reference_scores, mean_of_four=r.reference_mean),
        models_agreeing=r.models_agreeing, top_features=[SHAPFeature(**f) for f in r.top_features],
        shap_base_value=r.shap_base_value,
        feature_names=r.feature_names if include_features else [],
        feature_vector=r.feature_vector if include_features else [],
        input_warnings=r.input_warnings, feature_ms=r.feature_ms, model_ms=r.model_ms,
        inference_time_ms=r.inference_time_ms, cache_hit=r.cache_hit, model_version=r.model_version,
        feature_checksum=r.feature_checksum, timestamp=datetime.now(timezone.utc).isoformat())


def _classify(req: EmailScanRequest, pred: OdaneGuardPredictor, audit: PredictionLogger) -> ScanResponse:
    pid = str(uuid.uuid4())
    res = pred.predict(build_raw_email(req), include_shap=req.include_shap)
    audit.log_prediction(pid, res, {"sender": req.sender or "", "subject": req.subject or "", "source": req.source})
    log.info(f"[{pid[:8]}] {res.label} p={res.phishing_prob:.3f} {res.inference_time_ms:.1f}ms")
    return to_response(res, pid, req.include_features)


# ---------------------------------------------------------------- Table 5.1
@router.post("/classify", response_model=TaskAccepted, status_code=202,
             summary="Submit email for classification (asynchronous)")
async def classify(req: EmailScanRequest, bg: BackgroundTasks,
                   pred: OdaneGuardPredictor = Depends(get_predictor), audit: PredictionLogger = Depends(get_logger)):
    tid = str(uuid.uuid4())
    _tasks[tid] = {"status": "queued", "submitted": datetime.now(timezone.utc).isoformat()}

    def work():
        _tasks[tid]["status"] = "processing"
        try:
            _tasks[tid].update(status="complete", result=_classify(req, pred, audit).model_dump())
        except Exception as e:
            _tasks[tid].update(status="failed", error=str(e))
    bg.add_task(work)
    return TaskAccepted(task_id=tid, status="queued", result_url=f"/api/v1/result/{tid}")


@router.get("/result/{task_id}", summary="Retrieve classification result")
async def result(task_id: str):
    t = _tasks.get(task_id)
    if t is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Unknown task {task_id}")
    return {"task_id": task_id, **t}


@router.post("/bulk", response_model=BulkAccepted, status_code=202, summary="Process multiple emails in batch")
async def bulk(req: BatchScanRequest, bg: BackgroundTasks,
               pred: OdaneGuardPredictor = Depends(get_predictor), audit: PredictionLogger = Depends(get_logger)):
    ids = []
    for e in req.emails:
        e.include_shap = req.include_shap
        tid = str(uuid.uuid4()); ids.append(tid)
        _tasks[tid] = {"status": "queued", "submitted": datetime.now(timezone.utc).isoformat()}

        def work(e=e, tid=tid):
            try:
                _tasks[tid].update(status="complete", result=_classify(e, pred, audit).model_dump())
            except Exception as ex:
                _tasks[tid].update(status="failed", error=str(ex))
        bg.add_task(work)
    return BulkAccepted(task_ids=ids, status="queued")


@router.get("/domain/{domain:path}", summary="Query domain reputation score")
async def domain(domain: str, network: bool = True):
    return await asyncio.to_thread(url_analyser.analyse, domain, network)


@public_router.get("/health", summary="System health and service status")
async def health():
    p = _predictor
    return {
        "status": "operational" if p else "degraded: models not loaded",
        "models_loaded": list(p.models.keys()) if p else [],
        "decision_model": "xgboost (Platt-calibrated)" if p else None,
        "threshold": p.threshold if p else None,
        "model_version": MODEL_VERSION,
        "trained_at": p.meta.get("trained_at") if p else None,
        "uptime_seconds": round(time.time() - _start_time, 1),
        "cache": {"entries": len(p.cache.d), "hits": p.cache.hits, "misses": p.cache.misses} if p else None,
    }


# ---------------------------------------------------------------- synchronous / monitoring
@router.post("/scan", response_model=ScanResponse, summary="Classify a single email (synchronous)")
async def scan(req: EmailScanRequest, pred: OdaneGuardPredictor = Depends(get_predictor),
               audit: PredictionLogger = Depends(get_logger)):
    return await asyncio.to_thread(_classify, req, pred, audit)


@router.post("/scan/batch", response_model=BatchScanResponse, summary="Classify a batch (synchronous)")
async def scan_batch(req: BatchScanRequest, pred: OdaneGuardPredictor = Depends(get_predictor),
                     audit: PredictionLogger = Depends(get_logger)):
    t0 = time.perf_counter(); out = []
    for e in req.emails:
        e.include_shap = req.include_shap
        out.append(await asyncio.to_thread(_classify, e, pred, audit))
    return BatchScanResponse(results=out, total_scanned=len(out),
                             phishing_detected=sum(1 for r in out if r.label == "PHISHING"),
                             total_time_ms=round((time.perf_counter() - t0) * 1000, 2))


@router.get("/url", summary="Analyse a full URL (same as /domain)")
async def url(u: str = Query(..., description="URL to analyse"), network: bool = True):
    return await asyncio.to_thread(url_analyser.analyse, u, network)


@router.get("/status", summary="Alias of /health")
async def status_alias():
    return await health()


@router.get("/metrics", summary="Live monitoring metrics")
async def metrics(audit: PredictionLogger = Depends(get_logger)):
    s = audit.get_stats()
    s["uptime_seconds"] = round(time.time() - _start_time, 1)
    return s


@router.get("/detections", summary="Recent detections")
async def detections(n: int = 100, label: str = "", severity: str = "", search: str = "",
                     audit: PredictionLogger = Depends(get_logger)):
    keep = ("prediction_id", "timestamp", "sender", "subject", "label", "phishing_prob", "confidence",
            "severity", "action", "models_agreeing", "inference_time_ms", "source", "feedback")
    return [{k: r.get(k) for k in keep} for r in audit.get_recent(n, label, severity, search)]


@router.post("/feedback", summary="Submit a classification correction")
async def feedback(req: FeedbackRequest, audit: PredictionLogger = Depends(get_logger)):
    if not audit.record_feedback(req.prediction_id, req.true_label, req.feedback_note):
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Prediction {req.prediction_id} not found")
    return {"status": "recorded", "prediction_id": req.prediction_id}


@router.get("/features/{prediction_id}", summary="SHAP explanation for a past prediction")
async def features(prediction_id: str, audit: PredictionLogger = Depends(get_logger)):
    r = audit.get_record(prediction_id)
    if not r:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Prediction {prediction_id} not found")
    return {k: r.get(k) for k in ("prediction_id", "label", "phishing_prob", "shap_values", "shap_base_value",
                                  "top_features", "feature_vector", "feature_names")}


@router.get("/models/evaluation", summary="Evaluation report written by train.py")
async def evaluation():
    p = REPORT_DIR / "evaluation_report.json"
    if not p.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No evaluation report. Run train.py first.")
    return json.loads(p.read_text())


@router.get("/export/csv", response_class=PlainTextResponse, summary="SIEM export (CSV)")
async def export_csv(audit: PredictionLogger = Depends(get_logger)):
    return PlainTextResponse(audit.export_csv(), media_type="text/csv",
                             headers={"Content-Disposition": "attachment; filename=odane_guard_detections.csv"})


@router.get("/export/cef", response_class=PlainTextResponse, summary="SIEM export (Common Event Format)")
async def export_cef(audit: PredictionLogger = Depends(get_logger)):
    return PlainTextResponse(audit.export_cef(), media_type="text/plain")
