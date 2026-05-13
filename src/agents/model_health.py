from pathlib import Path
from typing import Dict, Any

import mlflow

from .llm_client import OllamaClient


class ModelHealthAgent:
    """
    Agente que monitorea la salud y estado de los modelos en MLflow.
    
    Funcionalidades:
    1. Consulta el MLflow Model Registry para obtener la versión más reciente
    2. Extrae métricas de evaluación (accuracy, f1, precision, recall)
    3. Compara métricas con versiones anteriores para detectar degradación
    4. Genera recomendaciones (mantener o reentrenar)
    5. Reporta el estado completo del modelo en lenguaje natural
    
    Datos consultados:
    - mlruns/: Registro local de MLflow con experimentos y versiones
    """
    def __init__(self, model_name: str = "credit_model"):
        self.model_name = model_name
        self.tracking_uri = Path(__file__).resolve().parents[2] / "mlruns"
        mlflow.set_tracking_uri(f"file://{self.tracking_uri.resolve()}")
        self.client = mlflow.tracking.MlflowClient()
        self.llm = OllamaClient()

    def status(self, query: str) -> Dict[str, Any]:
        """
        Obtiene el estado de salud del modelo más reciente.
        
        Proceso:
        1. Busca el modelo en el MLflow Model Registry
        2. Obtiene la versión más reciente ordenada por número
        3. Extrae métricas de evaluación de la ejecución
        4. Compara con versión anterior para detectar degradación
        5. Genera recomendación:
            - 'mantener': Si accuracy es igual o mejor que versión anterior
            - 'reentrenar': Si accuracy degradó respecto a versión anterior
        6. Genera respuesta en lenguaje natural
        
        Args:
            query: Pregunta del usuario (ej: '¿cómo está el modelo de segmentación?')
            
        Returns:
            Diccionario con:
                - answer: Estado del modelo en lenguaje natural
                - details: Análisis estructurado con métrica y recomendación
                - data_sources: Archivos MLflow consultados
            
            Si el modelo no existe:
                - answer: Mensaje indicando que no hay modelo registrado
                - details: Status 'missing'
        """
        try:
            registered = self.client.get_registered_model(self.model_name)
        except Exception:
            return {
                "answer": "No se encontró un modelo registrado todavía.",
                "details": {"model_name": self.model_name, "status": "missing"},
                "data_sources": [str(self.tracking_uri)],
            }

        versions = sorted(registered.latest_versions, key=lambda v: int(v.version))
        if not versions:
            return {
                "answer": "No hay versiones disponibles en el registro de modelos.",
                "details": {"model_name": self.model_name, "status": "no_versions"},
                "data_sources": [str(self.tracking_uri)],
            }
        latest = versions[-1]
        run = self.client.get_run(latest.run_id)
        metrics = {k: float(v) for k, v in run.data.metrics.items()}
        previous = versions[-2] if len(versions) > 1 else None
        recommendation = "mantener"
        if previous:
            previous_run = self.client.get_run(previous.run_id)
            prev_metrics = previous_run.data.metrics
            if metrics.get("accuracy", 0) < prev_metrics.get("accuracy", 0):
                recommendation = "reentrenar"
        details = {
                "model_name": self.model_name,
                "version": latest.version,
                "status": latest.status,
                "metrics": metrics,
                "recommendation": recommendation,
        }
        if previous:
            details["previous_version"] = previous.version
            details["metric_deltas"] = {
                "accuracy": float(metrics.get("accuracy", 0) - previous_run.data.metrics.get("accuracy", 0)),
                "f1_score": float(metrics.get("f1_score", 0) - previous_run.data.metrics.get("f1_score", 0)),
            }
        llm_answer = self._build_llm_response(query, details)
        answer = llm_answer or self._build_response(details)
        return {
            "answer": answer,
            "details": details,
            "data_sources": [str(self.tracking_uri)],
            "generation_mode": "ollama" if llm_answer else "fallback_rules",
        }

    def _build_llm_response(self, query: str, details: Dict[str, Any]) -> str:
        prompt = f"""
Eres un agente de salud de modelos ML.
Responde en español, de forma breve y operativa.
Usa únicamente los datos del contexto. No inventes versiones, métricas ni fechas.

Pregunta del usuario:
{query}

Contexto real de MLflow en JSON:
{details}

Tu respuesta debe incluir:
- última versión del modelo;
- métricas relevantes;
- comparación contra versión anterior si existe;
- recomendación operativa.
"""
        return self.llm.generate(prompt)

    def _build_response(self, details: Dict[str, Any]) -> str:
        metrics = details.get("metrics", {})
        return (
            f"El modelo '{self.model_name}' tiene la versión {details.get('version')} "
            f"con métricas accuracy {metrics.get('accuracy', 0):.3f} "
            f"y f1 {metrics.get('f1_score', 0):.3f}. "
            f"Recomendación: {details.get('recommendation')}."
        )
