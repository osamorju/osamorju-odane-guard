"""
Odane Guard - FastAPI application entry point

Run:
    python train.py --dataset data/emails.csv        # once, to create the models
    uvicorn main:app --host 0.0.0.0 --port 8000

    Swagger UI:   http://localhost:8000/docs
    Live tester:  http://localhost:8000/tester
"""

import logging
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse, RedirectResponse

from config import API_TITLE, API_DESCRIPTION, API_VERSION, API_HOST, API_PORT, CORS_ORIGINS
import api.routes as routes
from models.predictor import OdaneGuardPredictor
from utils.logger import PredictionLogger

logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(name)-26s  %(levelname)-7s  %(message)s")
log = logging.getLogger("odane_guard.main")
STATIC = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    routes._audit_log = PredictionLogger(persist=True)
    routes._start_time = time.time()
    try:
        routes._predictor = OdaneGuardPredictor.from_disk()
        log.info("Models loaded - system operational")
    except FileNotFoundError as e:
        log.warning(f"Trained models not found ({e}). Run: python train.py --dataset data/emails.csv")
    yield
    log.info("Odane Guard shutting down.")


app = FastAPI(title=API_TITLE, description=API_DESCRIPTION, version=API_VERSION, lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])


# ---- simple per-client rate limiting (sliding window) -------------------------
RATE_LIMIT_PER_MIN = 600
_hits: dict[str, deque] = defaultdict(deque)


@app.middleware("http")
async def rate_limit_and_timing(request: Request, call_next):
    if request.url.path.startswith("/api/"):
        ip = request.client.host if request.client else "unknown"
        q = _hits[ip]; now = time.time()
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= RATE_LIMIT_PER_MIN:
            return _problem(429, "Too Many Requests", "Rate limit exceeded; retry later.", request)
        q.append(now)
    t = time.perf_counter()
    resp = await call_next(request)
    resp.headers["X-Process-Time-Ms"] = f"{(time.perf_counter() - t) * 1000:.2f}"
    return resp


# ---- RFC 7807 problem details (Section 5.1.4) --------------------------------
def _problem(status: int, title: str, detail, request: Request) -> JSONResponse:
    return JSONResponse(status_code=status, media_type="application/problem+json",
                        content={"type": f"https://httpstatuses.io/{status}", "title": title,
                                 "status": status, "detail": detail, "instance": str(request.url.path)})


@app.exception_handler(HTTPException)
async def http_exc(request: Request, exc: HTTPException):
    return _problem(exc.status_code, {401: "Unauthorized", 404: "Not Found", 503: "Service Unavailable"}
                    .get(exc.status_code, "Error"), exc.detail, request)


@app.exception_handler(RequestValidationError)
async def validation_exc(request: Request, exc: RequestValidationError):
    return _problem(422, "Invalid request", [e.get("msg") for e in exc.errors()], request)


@app.exception_handler(Exception)
async def any_exc(request: Request, exc: Exception):
    log.error(f"Unhandled error on {request.url}: {exc}", exc_info=True)
    return _problem(500, "Internal Server Error", "Unexpected error; see server log.", request)


app.include_router(routes.public_router)
app.include_router(routes.router)


@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse("/tester") if (STATIC / "tester.html").exists() else {"service": "Odane Guard", "docs": "/docs"}


@app.get("/tester", include_in_schema=False)
async def tester():
    return FileResponse(STATIC / "tester.html")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=API_HOST, port=API_PORT, log_level="info")
