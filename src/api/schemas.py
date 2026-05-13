from pydantic import BaseModel
from typing import List, Optional


class AgentQuery(BaseModel):
    query: str


class ETLStep(BaseModel):
    step_name: str
    status: str
    start_time: str
    end_time: str
    duration_seconds: float
    rows_in: int
    rows_out: int
    error_message: Optional[str] = None


class ETLResponse(BaseModel):
    steps: List[ETLStep]
    success: bool
    timestamp: str


class AgentResponse(BaseModel):
    answer: str
    agent_used: str
    grounding_score: float
    verdict: str
    trace_id: str
    steps: List[str]
    generation_mode: Optional[str] = None


class ModelStatusResponse(BaseModel):
    model_name: str
    version: Optional[str]
    status: str
    metrics: Optional[dict] = None
    run_id: Optional[str]
    last_updated: Optional[int]


class HealthResponse(BaseModel):
    status: str
    mlflow_tracking: str
    last_etl_run: Optional[str]


class MetricsResponse(BaseModel):
    total_etl_runs: int
    failed_etl_runs: int
    average_etl_latency_ms: float
    total_agent_queries: int
    average_grounding_score: float
