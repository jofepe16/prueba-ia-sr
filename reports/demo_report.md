# Reporte de demostracion

Generado: 2026-05-13T01:55:13.318499Z

## Configuracion

- Archivo: `config/parametros_modelo.xlsx`
- Parametros: 2
- Mapas de segmento: 1
- Fechas de corte: 1

## ETL

- Estado general: exitoso
- Timestamp: 2026-05-13T01:55:07.297038Z

- extract_clients: success | filas salida: 5 | duracion: 0.008s
- extract_transactions: success | filas salida: 6 | duracion: 0.004s
- transform_data: success | filas salida: 6 | duracion: 0.051s
- load_data: success | filas salida: 6 | duracion: 0.030s


## Reentrenamiento

- Modelo: credit_model
- Version: 2
- Run ID: `1a9a533244784a13a8212cc34adde92c`
- Accuracy: 0.500
- F1: 0.000
- Precision: 0.000
- Recall: 0.000

## Estado del modelo

```json
{
  "model_name": "credit_model",
  "version": 2,
  "status": "READY",
  "metrics": {
    "accuracy": 0.5,
    "recall": 0.0,
    "precision": 0.0,
    "f1_score": 0.0
  },
  "run_id": "1a9a533244784a13a8212cc34adde92c",
  "last_updated": 1778637313295
}
```

## Agentes

- Que paso en la ultima ejecucion del ETL? -> pipeline_monitor | grounding 1.0: La última ejecución incluyó los pasos extract_clients, extract_transactions, transform_data, load_data. No hubo fallas registradas y el diagnóstico indica que el pipeline finalizó correctamente.
- Como esta el modelo de credito registrado? -> model_health | grounding 1.0: El modelo 'credit_model' tiene la versión 2 con métricas accuracy 0.500 y f1 0.000. Recomendación: mantener.

## Metricas API

```json
{
  "total_etl_runs": 6,
  "failed_etl_runs": 0,
  "average_etl_latency_ms": 253.12,
  "total_agent_queries": 6,
  "average_grounding_score": 1.0
}
```
