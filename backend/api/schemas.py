"""
Odane Guard - API schemas (Pydantic)
"""

from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field, field_validator, model_validator


class EmailScanRequest(BaseModel):
    raw_email: Optional[str] = Field(default=None, description="Full RFC 5322 email (headers + body).")
    subject: Optional[str] = Field(default=None, description="Subject (if raw_email is not provided).")
    body: Optional[str] = Field(default=None, description="Body text (if raw_email is not provided).")
    sender: Optional[str] = Field(default=None, description="Sender address.")
    headers: Optional[str] = Field(default=None, description="Optional raw header block (e.g. from Outlook) "
                                   "so that SPF/DKIM/DMARC and routing features can be computed.")
    include_shap: bool = True
    include_features: bool = True
    source: str = Field(default="api", description="Client identifier: api, outlook, dashboard, tester.")

    @model_validator(mode="after")
    def _need_content(self):
        if not (self.raw_email or self.body or self.subject):
            raise ValueError("Provide 'raw_email', or 'subject'/'body'.")
        return self


class BatchScanRequest(BaseModel):
    emails: list[EmailScanRequest] = Field(..., min_length=1, max_length=100)
    include_shap: bool = False


class FeedbackRequest(BaseModel):
    prediction_id: str
    true_label: str
    feedback_note: Optional[str] = Field(default=None, max_length=500)

    @field_validator("true_label")
    @classmethod
    def _label(cls, v):
        if v.upper() not in ("PHISHING", "LEGITIMATE"):
            raise ValueError("true_label must be PHISHING or LEGITIMATE")
        return v.upper()


class SHAPFeature(BaseModel):
    feature: str
    shap_value: float
    direction: str
    raw_value: float


class ReferenceScores(BaseModel):
    """Advisory only - never used to make the verdict."""
    random_forest: float
    logistic_regression: float
    decision_tree: float
    mean_of_four: float


class ScanResponse(BaseModel):
    prediction_id: str
    label: str
    phishing_prob: float = Field(description="Platt-calibrated XGBoost probability (decision score).")
    threshold: float
    confidence: str
    severity: str
    action: str
    xgboost_score: float
    xgboost_raw_score: float
    reference_scores: ReferenceScores
    models_agreeing: int
    top_features: list[SHAPFeature]
    shap_base_value: float
    feature_names: list[str] = []
    feature_vector: list[float] = []
    input_warnings: list[str] = []
    feature_ms: float
    model_ms: float
    inference_time_ms: float
    cache_hit: bool
    model_version: str
    feature_checksum: str
    timestamp: str


class BatchScanResponse(BaseModel):
    results: list[ScanResponse]
    total_scanned: int
    phishing_detected: int
    total_time_ms: float


class TaskAccepted(BaseModel):
    task_id: str
    status: str
    result_url: str


class BulkAccepted(BaseModel):
    task_ids: list[str]
    status: str
