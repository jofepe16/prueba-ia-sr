# Prueba Técnica - Ingeniero Sr de Inteligencia Artificial

Proyecto prototipo para orchestración ETL, monitoreo de modelos y agentes inteligentes.

## Estructura

- `src/etl/` - Orquestador ETL, pasos e instrumentación de logs.
- `src/ml/` - Reentrenamiento con MLflow y utilidades de tracking.
- `src/agents/` - Agentes de monitoreo, salud de modelos y grounding.
- `src/api/` - FastAPI REST API.
- `src/config/` - Cargador de parámetros desde Excel.
- `data/` - Datos de ejemplo para la prueba.
- `config/` - Configuración de umbrales y mapeos desde Excel.
- `logs/` - Logs estructurados generados en ejecución.

## Ejecutar localmente

### Preparar entorno

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Ejecutar API

```bash
uvicorn src.api.app:app --reload --host 0.0.0.0 --port 8000
```

API disponible en `http://127.0.0.1:8000`.

### Ejecutar MLflow local

En otra terminal:

```bash
source .venv/bin/activate
mlflow ui --backend-store-uri ./mlruns --port 5000
```

La interfaz queda disponible en `http://127.0.0.1:5000`.

### Ejecutar ETL local por API

```bash
curl -X POST http://127.0.0.1:8000/etl/run
```

### Ejecutar ETL local por script

```bash
.venv/bin/python -c "from src.etl.pipeline import run_etl; import json; print(json.dumps(run_etl(), indent=2, ensure_ascii=False))"
```

### Reentrenar modelo local

```bash
.venv/bin/python -c "from src.ml.retrain import retrain_model; import json; print(json.dumps(retrain_model(), indent=2, ensure_ascii=False))"
```

### Consultar último modelo local

```bash
.venv/bin/python -c "from src.ml.retrain import fetch_latest_model_status; import json; print(json.dumps(fetch_latest_model_status(), indent=2, ensure_ascii=False))"
```

### Consultar agentes local por script

```bash
.venv/bin/python -c "from src.agents.orchestrator import AgentOrchestrator; import json; print(json.dumps(AgentOrchestrator().route('¿qué pasó en la última ejecución del ETL?'), indent=2, ensure_ascii=False))"
```

```bash
.venv/bin/python -c "from src.agents.orchestrator import AgentOrchestrator; import json; print(json.dumps(AgentOrchestrator().route('¿cómo está el modelo de crédito?'), indent=2, ensure_ascii=False))"
```

### Validar configuración Excel local

```bash
.venv/bin/python -c "from pathlib import Path; from src.config.config_loader import load_config; print(load_config(Path('config/parametros_modelo.xlsx')))"
```

## Agentes con Ollama opcional

Por defecto los agentes generan respuestas con reglas determinísticas sobre datos reales.
Para usar un LLM local sin costo de API, instala Ollama y descarga un modelo:

```bash
ollama pull llama3.2
```

Luego activa el LLM local antes de ejecutar el API o la demo:

```bash
export USE_LOCAL_LLM=true
export OLLAMA_MODEL=llama3.2
```

Si Ollama no está disponible, los agentes usan automáticamente la respuesta de respaldo
basada en reglas.

## Demostración end-to-end

Para ejecutar el flujo completo sin levantar el API:

```bash
python scripts/run_demo.py
```

El script valida `config/parametros_modelo.xlsx`, corre el ETL, reentrena el modelo,
consulta los agentes y genera `reports/demo_report.md`.

## Diagrama del flujo

```text
data/clientes.xlsx + data/transacciones.csv
        |
        v
Pipeline ETL -> SQLite/Parquet + logs JSON
        |
        v
Reentrenamiento ML -> MLflow Tracking + Model Registry
        |
        v
Agentes operativos -> monitor ETL / salud modelo / grounding
        |
        v
FastAPI -> endpoints de operación y consulta
```

## Endpoints principales

- `GET /health`
- `POST /etl/run`
- `POST /agent/query`
- `GET /model/status`
- `GET /metrics`

Ejemplos `curl`:

```bash
curl http://127.0.0.1:8000/health
```

```bash
curl -X POST http://127.0.0.1:8000/etl/run
```

```bash
curl -X POST http://127.0.0.1:8000/agent/query \
  -H 'Content-Type: application/json' \
  -d '{"query": "¿qué pasó en la última ejecución del ETL?"}'
```

```bash
curl -X POST http://127.0.0.1:8000/agent/query \
  -H 'Content-Type: application/json' \
  -d '{"query": "¿cómo está el modelo de crédito?"}'
```

```bash
curl http://127.0.0.1:8000/model/status
```

```bash
curl http://127.0.0.1:8000/metrics
```

## Migración de dependencia Excel

El prototipo mantiene `config/parametros_modelo.xlsx` porque representa el estado
actual de muchos procesos operativos: umbrales, mapeos y fechas administrados en
Excel. Para reducir fragilidad, `src/config/config_loader.py` centraliza la lectura,
valida el esquema esperado (`key`, `value`, `type`, `min`, `max`, `description`),
verifica rangos numéricos y expone la configuración como `ModelConfig`.

Si un valor queda fuera de rango, el loader registra la alerta en
`logs/config_alerts.log` y detiene la carga con `ValueError`, evitando errores
silenciosos.

Para producción, la migración propuesta sería progresiva:

1. Congelar el esquema actual del Excel y versionarlo.
2. Migrar la configuración a YAML/JSON versionado o a una tabla administrada.
3. Validar cambios mediante PR o pipeline CI antes de desplegar.
4. Exponer la configuración mediante un servicio interno o tabla Delta/SQL.
5. Mantener compatibilidad temporal con Excel durante la transición.

## Docker

### Levantar servicios

```bash
docker compose up --build
```

Con Docker Compose se levantan ambos servicios:

- API: `http://127.0.0.1:8000`
- MLflow: `http://127.0.0.1:5000`

### Ejecutar ETL en Docker por API

```bash
curl -X POST http://127.0.0.1:8000/etl/run
```

### Ejecutar ETL en Docker por comando

```bash
docker compose exec api python -c "from src.etl.pipeline import run_etl; import json; print(json.dumps(run_etl(), indent=2, ensure_ascii=False))"
```

### Reentrenar modelo en Docker

```bash
docker compose exec api python -c "from src.ml.retrain import retrain_model; import json; print(json.dumps(retrain_model(), indent=2, ensure_ascii=False))"
```

### Consultar último modelo en Docker

```bash
docker compose exec api python -c "from src.ml.retrain import fetch_latest_model_status; import json; print(json.dumps(fetch_latest_model_status(), indent=2, ensure_ascii=False))"
```

### Consultar agentes en Docker

```bash
docker compose exec api python -c "from src.agents.orchestrator import AgentOrchestrator; import json; print(json.dumps(AgentOrchestrator().route('¿qué pasó en la última ejecución del ETL?'), indent=2, ensure_ascii=False))"
```

```bash
docker compose exec api python -c "from src.agents.orchestrator import AgentOrchestrator; import json; print(json.dumps(AgentOrchestrator().route('¿cómo está el modelo de crédito?'), indent=2, ensure_ascii=False))"
```

### Ver logs de contenedores

```bash
docker compose logs -f api
```

```bash
docker compose logs -f mlflow
```

### Apagar servicios

```bash
docker compose down
```

## Logs locales

```bash
tail -n 10 logs/etl_pipeline.log
```

```bash
tail -n 10 logs/etl_alerts.log
```

```bash
tail -n 10 logs/config_alerts.log
```

```bash
tail -n 10 logs/agent_traces.log
```

## Validación rápida

```bash
.venv/bin/python -m compileall src scripts
```

## Decisiones técnicas

- Se prioriza la claridad, trazabilidad y reproducibilidad sobre la complejidad del modelo.
- El pipeline ETL produce logs JSON estructurados y alertas separadas.
- El orquestador de agentes está diseñado para enrutar por intención y verificar grounding con datos reales.
- Los agentes usan reglas determinísticas como fallback y Ollama local como capa opcional de lenguaje natural.
- MLflow local permite demostrar tracking, artefactos y Model Registry sin depender de infraestructura externa.
- SQLite se usa como destino simple del ETL para facilitar inspección y reproducibilidad.

## Trade-offs

- El modelo ML es intencionalmente simple; el foco está en observabilidad, versionamiento e integración.
- El grounding usa heurísticas básicas; en producción se reemplazaría o complementaría con embeddings/evaluadores externos.
- El ruteo de agentes es por reglas para mantener claridad; un framework como LangGraph sería útil si el flujo creciera a ciclos multi-paso, herramientas dinámicas o memoria.
- La configuración sigue entrando por Excel para representar el estado actual, pero queda encapsulada y validada para facilitar la migración.
