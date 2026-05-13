# Agent Card

## pipeline_monitor

- Propósito: diagnosticar ejecuciones ETL a partir de logs.
- Datos consultados: `logs/etl_pipeline.log`, `logs/etl_alerts.log`.
- Generación de respuesta: reglas determinísticas por defecto; opcionalmente Ollama local si `USE_LOCAL_LLM=true`.
- Capacidades:
  - Identificar pasos de ETL ejecutados.
  - Detectar fallas y cuellos de botella.
  - Reportar alertas de calidad de datos.
- Limitaciones:
  - No accede a datos transaccionales directos, solo a logs.
  - Si los logs están incompletos, puede devolver información parcial.
- Trazabilidad:
  - Registra `trace_id`, `agent_name`, `timestamp`, `query`, `tokens_estimados`, `latency_ms`, `reasoning_steps`, `grounding_score`, `data_sources_consulted`, `generation_mode`.
- Riesgos de alucinación:
  - Puede sobregeneralizar causas si el LLM local redacta con poco contexto.
  - Mitigación: el prompt restringe la respuesta al contexto real, existe fallback determinístico y el `grounding_verifier` revisa fuentes/detalles antes de devolver el resultado.

## model_health

- Propósito: revisar el estado de los modelos en MLflow.
- Datos consultados: `mlruns/` local y el registro de modelos de MLflow.
- Generación de respuesta: reglas determinísticas por defecto; opcionalmente Ollama local si `USE_LOCAL_LLM=true`.
- Capacidades:
  - Identificar versión más reciente.
  - Reportar métricas y degradaciones.
  - Recomendar acciones como reentrenar o investigar.
- Limitaciones:
  - Requiere que los experimentos y versiones estén registrados en MLflow.
  - No calcula drift en línea, solo compara métricas históricas.
- Trazabilidad:
  - Registra `trace_id`, `agent_name`, `timestamp`, `query`, `tokens_estimados`, `latency_ms`, `reasoning_steps`, `grounding_score`, `data_sources_consulted`, `generation_mode`.
- Riesgos de alucinación:
  - Puede interpretar degradación como drift real aunque solo compara métricas históricas.
  - Mitigación: la respuesta se basa en MLflow, reporta métricas/versiones concretas y pasa por verificación de grounding.

## grounding_verifier

- Propósito: validar que las respuestas de los agentes estén apoyadas en datos reales.
- Datos consultados: `logs/etl_pipeline.log`, `mlruns/`.
- Capacidades:
  - Clasificar respuestas como `factual`, `parcialmente grounded`, `riesgo de alucinación`.
  - Calcular un `grounding_score` basado en consistencia entre respuesta y fuentes.
- Limitaciones:
  - Usa heurística de coincidencia, no embeddings reales.
  - Está diseñada como un checkpoint de seguridad, no como un verificador perfecto.
- Trazabilidad:
  - Su resultado se incorpora en cada traza de `logs/agent_traces.log` mediante `grounding_score`, `verdict` y fuentes revisadas.
- Riesgos de alucinación:
  - Puede marcar como factual una respuesta que tenga estructura y fuentes pero omita matices.
  - Mitigación: mantiene el score explícito, registra fuentes consultadas y permite auditar la respuesta con los logs/MLflow originales.
