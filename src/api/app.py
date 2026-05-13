import json
import time
from datetime import datetime
from pathlib import Path
from typing import List

from fastapi import FastAPI, HTTPException

from src.etl.pipeline import run_etl
from src.agents.orchestrator import AgentOrchestrator
from src.ml.retrain import fetch_latest_model_status
from src.api.schemas import AgentQuery, ETLResponse, AgentResponse, ModelStatusResponse, HealthResponse, MetricsResponse

app = FastAPI(title="Prueba IA Sr", version="1.0")
BASE_DIR = Path(__file__).resolve().parents[2]
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)
ETL_LOG = LOG_DIR / "etl_pipeline.log"
TRACE_LOG = LOG_DIR / "agent_traces.log"


def _read_json_line_file(path: Path) -> List[dict]:
    if not path.exists():
        return []
    items = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            try:
                items.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return items


@app.get("/health", response_model=HealthResponse)
def health():
    mlflow_status = "connected"
    last_etl_run = None
    steps = _read_json_line_file(ETL_LOG)
    if steps:
        last_etl_run = steps[-1].get("end_time")
    return {
        "status": "ok",
        "mlflow_tracking": mlflow_status,
        "last_etl_run": last_etl_run,
    }


@app.post("/etl/run", response_model=ETLResponse)
def etl_run():
    result = run_etl()
    return result


@app.post("/agent/query", response_model=AgentResponse)
def agent_query(payload: AgentQuery):
    orchestrator = AgentOrchestrator()
    result = orchestrator.route(payload.query)
    return result


@app.get("/model/status", response_model=ModelStatusResponse)
def model_status():
    try:
        info = fetch_latest_model_status()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    if info.get("version") is not None:
        info["version"] = str(info["version"])
    return info


@app.get("/metrics", response_model=MetricsResponse)
def metrics():
    etl_steps = _read_json_line_file(ETL_LOG)
    traces = _read_json_line_file(TRACE_LOG)
    total_runs = len(etl_steps) // 4 if etl_steps else 0
    failed_runs = sum(1 for step in etl_steps if step.get("status") == "failed")
    latency_ms = sum(step.get("duration_seconds", 0) * 1000 for step in etl_steps)
    average_latency = (latency_ms / len(etl_steps)) if etl_steps else 0.0
    total_queries = len(traces)
    average_grounding = sum(trace.get("grounding_score", 0) for trace in traces) / total_queries if total_queries else 0.0
    return {
        "total_etl_runs": total_runs,
        "failed_etl_runs": failed_runs,
        "average_etl_latency_ms": round(average_latency, 2),
        "total_agent_queries": total_queries,
        "average_grounding_score": round(average_grounding, 2),
    }
