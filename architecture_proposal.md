# Propuesta de Arquitectura para Producción

<img src="./docs/architecture_diagram.png" alt="Arquitectura propuesta" width="75%">

El diagrama muestra la evolución desde fuentes legacy y Excel hacia una arquitectura
operativa con Databricks, MLflow, servicios en Azure y trazabilidad AgentOps.

## Fuentes y legado

- Identificar dependencias actuales en Excel, archivos CSV, bases de datos, scripts `.bat` y SQL.
- Clasificar qué procesos son fuentes de datos, qué procesos transforman datos y cuáles solo parametrizan reglas de negocio.
- Mantener compatibilidad temporal con los archivos actuales mientras se migra a servicios y jobs versionados.

## Databricks y capa de datos

- Uso de Databricks Jobs o Azure Data Factory para reemplazar el orquestador Python local.
- ETL en Databricks usando notebooks parametrizados y Delta Lake para almacenar tablas.
- Separación progresiva en capas bronze/silver/gold para datos crudos, limpios y listos para consumo.
- Entrenamiento de modelos como jobs versionados que leen datos validados desde Delta Lake.
- Monitoreo con Databricks Jobs UI, métricas de tarea y logs estructurados en Azure Log Analytics.

## MLflow en producción

- Preferencia por MLflow gestionado en Databricks si ya existe la plataforma.
- Alternativa self-hosted en AKS con backend PostgreSQL y artefactos en Azure Blob Storage.
- Registrar modelos en MLflow Model Registry con políticas de transición entre `Staging` y `Production`.
- Registrar parámetros, métricas, artefactos, tags comparativos y linaje de datasets para auditoría.

## Azure e infraestructura

- AKS para la API y servicios de agentes.
- Azure Container Registry para imágenes Docker.
- Azure Key Vault para secretos como credenciales de MLflow y storage.
- Azure Monitor / Application Insights para latencia, errores y métricas operativas.
- Azure Blob Storage o ADLS para artefactos, logs persistentes y salidas batch.

## Producción de agentes

- Desplegar agentes como servicios REST independientes.
- Implementar AgentOps con trazabilidad completa en un datastore central.
- Usar LangSmith o un servicio similar para seguimiento de prompts y razonamientos.
- Integrar un verificador externo para reducir alucinaciones.
- Mantener el principio del prototipo: los agentes consultan fuentes reales; el LLM redacta y el verificador revisa grounding.

## Migración de Excel

- Reemplazar `parametros_modelo.xlsx` con un servicio de configuración en DB o un archivo YAML/JSON versionado.
- Validar esquema con un pipeline de despliegue.
- Gestionar cambios de umbrales mediante PR y revisión de datos.
- Exponer configuración como tabla Delta/SQL o API interna para que jobs y agentes consuman la misma fuente confiable.

## Migración progresiva

1. Identificar archivos `.bat`, scripts SQL y procesos Excel existentes, y mapear dependencias.
2. Extraer los datos de Excel y normalizarlos en un almacén de datos.
3. Reescribir cada paso como un job orquestado en Databricks.
4. Validar resultados contra la versión legacy antes de cambiar la fuente de producción.
