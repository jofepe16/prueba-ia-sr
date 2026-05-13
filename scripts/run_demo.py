import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict


BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.agents.orchestrator import AgentOrchestrator
from src.api.app import metrics as api_metrics
from src.config.config_loader import load_config
from src.etl.pipeline import run_etl
from src.ml.retrain import fetch_latest_model_status, retrain_model


DEFAULT_REPORT_PATH = BASE_DIR / "reports" / "demo_report.md"
CONFIG_PATH = BASE_DIR / "config" / "parametros_modelo.xlsx"


def _json_default(value: Any) -> str:
    if isinstance(value, Path):
        return str(value)
    return str(value)


def _compact_step(step: Dict[str, Any]) -> str:
    status = step.get("status", "unknown")
    name = step.get("step_name", "step")
    rows_out = step.get("rows_out", 0)
    duration = step.get("duration_seconds", 0)
    return f"- {name}: {status} | filas salida: {rows_out} | duracion: {duration:.3f}s"


def _write_markdown_report(report_path: Path, payload: Dict[str, Any]) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    etl_steps = "\n".join(_compact_step(step) for step in payload["etl"]["steps"])
    content = f"""# Reporte de demostracion

Generado: {payload["generated_at"]}

## Configuracion

- Archivo: `{CONFIG_PATH.relative_to(BASE_DIR)}`
- Parametros: {len(payload["config"]["thresholds"])}
- Mapas de segmento: {len(payload["config"]["segment_map"])}
- Fechas de corte: {len(payload["config"]["cutoff_dates"])}

## ETL

- Estado general: {"exitoso" if payload["etl"]["success"] else "fallido"}
- Timestamp: {payload["etl"]["timestamp"]}

{etl_steps}
"""
    if "error" in payload:
        content += f"""
## Diagnostico

{payload["error"]}
"""
    else:
        model_metrics = payload["training"].get("metrics", {})
        agent_lines = "\n".join(
            f"- {item['query']} -> {item['agent_used']} | grounding {item['grounding_score']}: {item['answer']}"
            for item in payload["agents"]
        )
        content += f"""

## Reentrenamiento

- Modelo: {payload["training"]["model_name"]}
- Version: {payload["training"]["model_version"]}
- Run ID: `{payload["training"]["run_id"]}`
- Accuracy: {model_metrics.get("accuracy", 0):.3f}
- F1: {model_metrics.get("f1_score", 0):.3f}
- Precision: {model_metrics.get("precision", 0):.3f}
- Recall: {model_metrics.get("recall", 0):.3f}

## Estado del modelo

```json
{json.dumps(payload["model_status"], indent=2, ensure_ascii=False, default=_json_default)}
```

## Agentes

{agent_lines}

## Metricas API

```json
{json.dumps(payload["api_metrics"], indent=2, ensure_ascii=False, default=_json_default)}
```
"""
    report_path.write_text(content, encoding="utf-8")


def run_demo(report_path: Path = DEFAULT_REPORT_PATH) -> Dict[str, Any]:
    config = load_config(CONFIG_PATH)
    etl_result = run_etl()
    if not etl_result["success"]:
        payload = {
            "generated_at": datetime.utcnow().isoformat() + "Z",
            "config": {
                "thresholds": config.thresholds,
                "segment_map": config.segment_map,
                "cutoff_dates": config.cutoff_dates,
            },
            "etl": etl_result,
            "error": "El ETL fallo; se detuvo la demostracion antes del reentrenamiento.",
        }
        _write_markdown_report(report_path, payload)
        return payload

    training_result = retrain_model()
    model_status = fetch_latest_model_status()

    orchestrator = AgentOrchestrator()
    queries = [
        "Que paso en la ultima ejecucion del ETL?",
        "Como esta el modelo de credito registrado?",
    ]
    agent_results = [{"query": query, **orchestrator.route(query)} for query in queries]

    payload = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "config": {
            "thresholds": config.thresholds,
            "segment_map": config.segment_map,
            "cutoff_dates": config.cutoff_dates,
        },
        "etl": etl_result,
        "training": training_result,
        "model_status": model_status,
        "agents": agent_results,
        "api_metrics": api_metrics(),
        "report_path": str(report_path),
    }
    _write_markdown_report(report_path, payload)
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Ejecuta una demostracion end-to-end del prototipo.")
    parser.add_argument(
        "--report",
        type=Path,
        default=DEFAULT_REPORT_PATH,
        help="Ruta del reporte Markdown generado.",
    )
    args = parser.parse_args()

    result = run_demo(args.report)
    print(json.dumps(result, indent=2, ensure_ascii=False, default=_json_default))


if __name__ == "__main__":
    main()
