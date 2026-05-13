# Resumen Ejecutivo - Prueba Ingeniero Sr de Inteligencia Artificial

## 1. Objetivo

Este prototipo aborda tres retos operativos descritos en la prueba técnica:

- Pipelines ETL frágiles, con poca trazabilidad y diagnóstico difícil.
- Modelos de machine learning sin observabilidad, versionamiento ni seguimiento de métricas.
- Dependencias operativas en archivos Excel usados como fuente de datos o configuración.

La solución implementa un flujo integral con ETL monitoreado, registro de modelos en MLflow, agentes operativos con verificación de grounding, API REST, configuración validada desde Excel y empaquetamiento con Docker.

## 2. Componentes Implementados

| Componente | Archivos principales | Propósito |
| --- | --- | --- |
| ETL | `src/etl/pipeline.py`, `src/etl/steps.py`, `src/etl/logger.py` | Extraer, transformar, validar, cargar y registrar ejecución |
| MLflow | `src/ml/retrain.py`, `src/ml/mlflow_client.py` | Reentrenar, registrar métricas, artefactos y versiones |
| Agentes | `src/agents/` | Diagnóstico ETL, salud de modelos, grounding y orquestación |
| API | `src/api/app.py`, `src/api/schemas.py` | Exponer endpoints operativos con FastAPI |
| Configuración | `src/config/config_loader.py` | Leer y validar `config/parametros_modelo.xlsx` |
| Infraestructura | `Dockerfile`, `docker-compose.yml` | Ejecutar API y MLflow en contenedores |
| Documentación | `README.md`, `agent_card.md`, `architecture_proposal.md` | Guía de ejecución, agentes y arquitectura objetivo |

## 3. Flujo de Solución

```text
Excel + CSV
   |
   v
Pipeline ETL con validaciones
   |
   +-- SQLite / Parquet
   +-- logs JSON
   +-- alertas
   |
   v
Reentrenamiento ML
   |
   +-- MLflow Tracking
   +-- Model Registry
   +-- artefactos
   |
   v
Agentes operativos
   |
   +-- Monitor ETL
   +-- Salud de modelo
   +-- Verificador grounding
   |
   v
API REST FastAPI
```

## 4. ETL con Monitoreo

El pipeline ETL está dividido en funciones independientes:

- `extract_clients`: lee `data/clients.xlsx`.
- `extract_transactions`: lee `data/transacciones.csv`.
- `transform_data`: normaliza columnas, convierte tipos, limpia datos y une fuentes.
- `load_data`: escribe el resultado en SQLite o Parquet.

Cada paso registra:

- nombre del paso;
- estado de ejecución;
- hora de inicio y fin;
- duración;
- filas de entrada y salida;
- mensaje de error si aplica.

Los logs quedan en `logs/etl_pipeline.log` y las alertas de calidad en `logs/etl_alerts.log`.

## 5. MLflow y Reentrenamiento

El módulo `src/ml/retrain.py` entrena un modelo `LogisticRegression` usando los datos generados por el ETL. La implementación registra en MLflow:

- parámetros del modelo;
- métricas de evaluación;
- artefacto serializado;
- versión en Model Registry;
- tags comparativos contra la versión anterior.

El objetivo no es optimizar el desempeño del modelo, sino demostrar observabilidad, trazabilidad, versionamiento y comparación entre ejecuciones.

## 6. Sistema Multi-Agente

La solución implementa agentes operativos especializados:

- `pipeline_monitor`: analiza logs ETL y diagnostica fallas, alertas y cuellos de botella.
- `model_health`: consulta MLflow y reporta estado, métricas y recomendación del modelo.
- `grounding_verifier`: valida que la respuesta esté soportada por fuentes reales.
- `orchestrator`: recibe la consulta, selecciona el agente correcto y registra la trazabilidad.

Los agentes pueden generar respuestas con Ollama local si `USE_LOCAL_LLM=true`. Si Ollama no está disponible, usan fallback determinístico basado en reglas. La respuesta indica el modo usado mediante `generation_mode`.

Cada ejecución de agente registra trazas en `logs/agent_traces.log`, incluyendo `trace_id`, agente usado, latencia, fuentes consultadas, pasos de razonamiento y grounding score.

## 7. API REST

La API está implementada con FastAPI y expone:

- `GET /health`
- `POST /etl/run`
- `POST /agent/query`
- `GET /model/status`
- `GET /metrics`

Esto permite ejecutar el pipeline, consultar agentes, revisar estado del modelo y obtener métricas operativas.

## 8. Configuración Excel

El archivo `config/parametros_modelo.xlsx` centraliza parámetros operativos como umbrales, mapeos y fechas de corte.

`src/config/config_loader.py`:

- lee el Excel;
- valida columnas esperadas;
- valida tipos y rangos;
- expone una dataclass `ModelConfig`;
- registra alertas en `logs/config_alerts.log` si detecta valores fuera de rango.

La estrategia propuesta para producción es migrar progresivamente esta configuración a YAML/JSON versionado, tabla administrada o servicio interno de configuración.

## 9. Docker

El `Dockerfile` empaqueta el código sobre `python:3.11-slim`, instala dependencias y ejecuta la API con Uvicorn.

`docker-compose.yml` levanta:

- `api`: FastAPI en puerto 8000;
- `mlflow`: MLflow en puerto 5000;
- volumen compartido `./mlruns:/app/mlruns` para artefactos y tracking.

## 10. Arquitectura Objetivo

La propuesta de producción contempla:

- Databricks Jobs para orquestación ETL y entrenamiento.
- Delta Lake como capa de datos.
- MLflow gestionado en Databricks o self-hosted en AKS.
- Azure Key Vault para secretos.
- Azure Monitor / Application Insights para métricas y logs.
- AgentOps con LangSmith, OpenTelemetry o trazabilidad custom.
- Migración progresiva de `.bat`, SQL y Excel hacia jobs versionados.

## 11. Decisiones y Trade-offs

- Se priorizó claridad y trazabilidad sobre sofisticación del modelo.
- El LLM se usa como capa opcional de redacción, no como fuente de verdad.
- El sistema conserva fallback determinístico para evitar dependencia dura de Ollama.
- El grounding es heurístico y puede evolucionar a embeddings o evaluadores externos.
- El uso de SQLite y MLflow local facilita reproducibilidad en un entorno de prueba.

## 12. Conclusión

El prototipo demuestra una base funcional para operar pipelines y modelos con mayor trazabilidad. La solución integra ingeniería de datos, MLflow, agentes especializados, grounding, API REST, Docker y documentación de arquitectura, manteniendo un diseño pragmático y extensible para una futura implementación en producción.
