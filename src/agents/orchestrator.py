import time
import uuid
from pathlib import Path
from typing import Dict, Any

from .monitor import ETLMonitorAgent
from .model_health import ModelHealthAgent
from .grounding import GroundingVerifier


class AgentOrchestrator:
    def __init__(self):
        self.monitor = ETLMonitorAgent()
        self.model_agent = ModelHealthAgent()
        self.verifier = GroundingVerifier()

    def route(self, query: str) -> Dict[str, Any]:
        start = time.time()
        agent_used = self._select_agent(query)
        if agent_used == "pipeline_monitor":
            result = self.monitor.diagnose(query)
        else:
            result = self.model_agent.status(query)

        grounding = self.verifier.evaluate(result)
        trace = {
            "trace_id": str(uuid.uuid4()),
            "agent_name": agent_used,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "query": query,
            "tokens_estimados": 30,
            "latency_ms": int((time.time() - start) * 1000),
            "reasoning_steps": ["selección agente", "consulta datos", "generación respuesta", "verificación grounding"],
            "grounding_score": grounding["grounding_score"],
            "data_sources_consulted": result.get("data_sources", []),
            "generation_mode": result.get("generation_mode", "unknown"),
            "verdict": grounding["verdict"],
            "answer": result.get("answer"),
        }
        self.verifier.log_trace(trace)
        return {
            "answer": result.get("answer"),
            "agent_used": agent_used,
            "grounding_score": grounding["grounding_score"],
            "verdict": grounding["verdict"],
            "trace_id": trace["trace_id"],
            "steps": trace["reasoning_steps"],
            "generation_mode": result.get("generation_mode", "unknown"),
        }

    def _select_agent(self, query: str) -> str:
        lower = query.lower()
        if "etl" in lower or "última ejecución" in lower or "pipeline" in lower or "logs" in lower:
            return "pipeline_monitor"
        return "model_health"
