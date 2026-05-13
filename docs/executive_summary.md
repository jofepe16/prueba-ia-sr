# Guia ejecutiva de sustentacion

## 1. Resumen ejecutivo

Este prototipo demuestra una plataforma minima para operar pipelines ETL, modelos ML y agentes de diagnostico sobre fuentes reales. La solucion responde a tres problemas del enunciado: ETLs fragiles sin trazabilidad, modelos sin observabilidad y dependencia operativa de Excel.

El proyecto implementa:

- Pipeline ETL multi-paso con logs JSON y alertas.
- Registro y versionamiento de modelos con MLflow local.
- Agentes operativos para diagnosticar ETL y salud de modelos.
- Verificador de grounding para reducir respuestas no fundamentadas.
- API REST con FastAPI.
- Loader validado para configuracion Excel.
- Dockerfile y docker-compose para ejecutar API y MLflow.

La idea central es que el LLM no sea la fuente de verdad. Los agentes consultan logs, MLflow y configuracion real; Ollama se usa de forma opcional para redactar respuestas en lenguaje natural. Si Ollama falla, existe fallback deterministico.

## 2. Mapeo contra el PDF

| Requisito | Implementacion |
| --- | --- |
| ETL multi-paso | `src/etl/pipeline.py`, `src/etl/steps.py` |
| Logs JSON y alertas | `logs/etl_pipeline.log`, `logs/etl_alerts.log` |
| Datos Excel/CSV | `data/clients.xlsx`, `data/transacciones.csv` |
| Modelo simple | `LogisticRegression` en `src/ml/retrain.py` |
| MLflow local | `mlruns/`, Model Registry `credit_model` |
| Reentrenamiento | `retrain_model()` lee datos frescos, entrena y compara |
| Agente monitor ETL | `src/agents/monitor.py` |
| Agente salud modelo | `src/agents/model_health.py` |
| Grounding | `src/agents/grounding.py` |
| Orquestador | `src/agents/orchestrator.py` |
| AgentOps | `logs/agent_traces.log` |
| API REST | `src/api/app.py` |
| Configuracion Excel | `src/config/config_loader.py` |
| Docker | `Dockerfile`, `docker-compose.yml` |
| Documentacion | `README.md`, `agent_card.md`, `architecture_proposal.md` |

## 3. Arquitectura de la solucion

```text
Excel + CSV
   |
   v
Pipeline ETL
   |
   +-- SQLite / Parquet
   +-- logs estructurados
   |
   v
Reentrenamiento ML
   |
   +-- MLflow Tracking
   +-- Model Registry
   |
   v
Agentes operativos
   |
   +-- Monitor ETL
   +-- Salud de modelo
   +-- Verificador grounding
   |
   v
FastAPI
```

## 4. ETL y monitoreo

El ETL esta dividido en pasos independientes:

- `extract_clients`: lee `data/clients.xlsx`.
- `extract_transactions`: lee `data/transacciones.csv`.
- `transform_data`: normaliza columnas, convierte tipos, limpia datos, elimina registros invalidos y une fuentes.
- `load_data`: escribe el resultado en SQLite o Parquet.

Cada paso registra:

- `step_name`
- `status`
- `start_time`
- `end_time`
- `duration_seconds`
- `rows_in`
- `rows_out`
- `error_message`

Las validaciones de calidad detectan campos con mas de 30% de nulos y textos excesivamente largos. Cuando hay problemas, se registra alerta en `logs/etl_alerts.log`.

Frase para sustentacion:

> El pipeline no solo transforma datos; tambien deja evidencia operacional de que ocurrio, cuanto tardo, cuantas filas proceso y que alertas de calidad aparecieron.

## 5. MLflow y reentrenamiento

El script `src/ml/retrain.py` usa los datos generados por el ETL para entrenar un modelo simple de clasificacion de riesgo.

Registra en MLflow:

- Parametros: `model_type`, `solver`, `max_iter`.
- Metricas: `accuracy`, `f1_score`, `precision`, `recall`.
- Artefactos: modelo serializado.
- Model Registry: nuevas versiones de `credit_model`.
- Tags comparativos: version anterior, deltas de metricas y recomendacion.

Es normal que las metricas sean iguales cuando se usa el mismo dataset, misma semilla y mismo modelo. Lo importante para la prueba es demostrar tracking, versionamiento y comparacion.

Frase para sustentacion:

> La sofisticacion del modelo no es el foco; el foco es que el entrenamiento sea observable, versionado y comparable contra ejecuciones anteriores.

## 6. Agentes con Ollama y fallback

La Parte 3 se implementa como agentes operativos ligeros:

- `pipeline_monitor`: diagnostica ejecuciones ETL desde logs.
- `model_health`: consulta MLflow y evalua la ultima version del modelo.
- `grounding_verifier`: valida si la respuesta esta soportada por datos reales.
- `orchestrator`: enruta la pregunta al agente correcto y registra la traza.

Ollama es opcional. Cuando `USE_LOCAL_LLM=true`, el agente construye un prompt con contexto real y Ollama redacta la respuesta. Si Ollama no esta disponible o tarda demasiado, el sistema usa fallback por reglas.

La respuesta indica el origen con:

- `generation_mode: "ollama"`
- `generation_mode: "fallback_rules"`

Frase para sustentacion:

> Los agentes no son un chatbot generico. Son agentes especializados que consultan fuentes reales, razonan sobre el estado operativo y dejan trazabilidad.

## 7. API REST

La API se implementa con FastAPI en `src/api/app.py`.

Endpoints:

- `GET /health`
- `POST /etl/run`
- `POST /agent/query`
- `GET /model/status`
- `GET /metrics`

Ejemplo:

```bash
curl -X POST http://127.0.0.1:8000/agent/query \
  -H 'Content-Type: application/json' \
  -d '{"query": "¿qué pasó en la última ejecución del ETL?"}'
```

## 8. Configuracion Excel y migracion

El archivo `config/parametros_modelo.xlsx` representa una dependencia operativa comun: parametros administrados en Excel.

`src/config/config_loader.py`:

- lee el Excel;
- valida esquema;
- valida tipos y rangos;
- genera alertas en `logs/config_alerts.log` si algo queda fuera de rango;
- expone `ModelConfig` como dataclass tipado.

Estrategia de migracion:

1. Congelar y versionar el esquema actual.
2. Migrar a YAML/JSON versionado o tabla administrada.
3. Validar cambios en CI o PR.
4. Exponer parametros via servicio interno o tabla Delta/SQL.
5. Mantener compatibilidad temporal con Excel durante la transicion.

## 9. Docker

El `Dockerfile` empaqueta la aplicacion sobre `python:3.11-slim`, instala dependencias y ejecuta FastAPI con Uvicorn.

`docker-compose.yml` levanta:

- `api`: FastAPI en puerto 8000.
- `mlflow`: MLflow en puerto 5000 con backend SQLite.
- Volumen compartido `./mlruns:/app/mlruns` para persistir artefactos.

Comando:

```bash
docker compose up --build
```

## 10. Demo sugerida en vivo

1. Levantar API:

```bash
uvicorn src.api.app:app --reload --host 0.0.0.0 --port 8000
```

2. Levantar MLflow:

```bash
mlflow ui --backend-store-uri ./mlruns --port 5000
```

3. Ejecutar ETL:

```bash
curl -X POST http://127.0.0.1:8000/etl/run
```

4. Reentrenar:

```bash
.venv/bin/python -c "from src.ml.retrain import retrain_model; import json; print(json.dumps(retrain_model(), indent=2, ensure_ascii=False))"
```

5. Consultar agente:

```bash
curl -X POST http://127.0.0.1:8000/agent/query \
  -H 'Content-Type: application/json' \
  -d '{"query": "¿cómo está el modelo de crédito?"}'
```

6. Mostrar trazas:

```bash
tail -n 5 logs/agent_traces.log
```

## 11. Trade-offs

- Se usa un modelo simple porque el foco es observabilidad y versionamiento.
- El grounding es heuristico; en produccion se puede mejorar con embeddings o evaluadores externos.
- El orquestador usa reglas simples; LangGraph seria util si el flujo creciera a herramientas dinamicas, memoria o ciclos multi-paso.
- Ollama evita costos de API, pero requiere recursos locales y puede tardar.
- Excel se mantiene por compatibilidad, pero queda encapsulado para facilitar migracion.

## 12. Evolucion a produccion

- Databricks Jobs para ETL y entrenamiento.
- Delta Lake como capa de datos.
- MLflow gestionado en Databricks o self-hosted en AKS.
- Azure Key Vault para secretos.
- Azure Monitor / Application Insights para observabilidad.
- AgentOps real con LangSmith, OpenTelemetry o datastore propio.
- Migracion progresiva de `.bat`, SQL y Excel hacia jobs versionados.

## 13. Cierre

Este prototipo prioriza claridad, trazabilidad y pragmatismo. La solucion no intenta construir un sistema excesivamente complejo; demuestra como pasar de procesos fragiles a una arquitectura observable, versionada y asistida por agentes.
