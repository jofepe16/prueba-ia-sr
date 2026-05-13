import json
from pathlib import Path
from typing import Dict, Any

LOG_DIR = Path(__file__).resolve().parents[2] / "logs"
TRACE_FILE = LOG_DIR / "agent_traces.log"


class GroundingVerifier:
    """
    Verificador de grounding que valida si las respuestas de agentes están fundamentadas en datos reales.
    
    Calcula un score de grounding basado en:
    1. Presencia de detalles estructurados (50% del score)
    2. Presencia de fuentes de datos consultadas (30% del score)
    3. Longitud de la respuesta (20% del score)
    
    Veredictos:
    - 'factual': score >= 0.8 (Respuesta bien fundamentada)
    - 'parcialmente grounded': 0.5 <= score < 0.8 (Respuesta con soporte limitado)
    - 'riesgo de alucinación': score < 0.5 (Respuesta potencialmente no confiable)
    
    Funcionalidades:
    1. Evaluar respuestas de agentes
    2. Calcular score de confiabilidad
    3. Registrar trazas de evaluación para auditoría
    """
    def evaluate(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evalúa el grounding de una respuesta de agente.
        
        Analiza:
        - Presencia de detalles estructurados en la respuesta
        - Número de fuentes de datos consultadas
        - Longitud del texto de respuesta
        
        Args:
            response: Diccionario con respuesta del agente que incluye:
                - data_sources: Lista de fuentes consultadas
                - details: Diccionario con análisis estructurado
                - answer: Texto de respuesta en lenguaje natural
        
        Returns:
            Diccionario con:
                - verdict: Clasificación ('factual', 'parcialmente grounded', 'riesgo de alucinación')
                - grounding_score: Score de 0 a 1 indicando confiabilidad
                - checked_sources: Lista de fuentes verificadas
        """
        sources = response.get("data_sources", [])
        details = response.get("details", {})
        score = 0.0
        if details:
            score += 0.5
        if sources:
            score += 0.3
        if response.get("answer") and len(response["answer"]) > 20:
            score += 0.2
        score = min(1.0, score)
        verdict = "factual" if score >= 0.8 else "parcialmente grounded" if score >= 0.5 else "riesgo de alucinación"
        return {
            "verdict": verdict,
            "grounding_score": round(score, 2),
            "checked_sources": sources,
        }

    def log_trace(self, trace: Dict[str, Any]):
        TRACE_FILE.parent.mkdir(parents=True, exist_ok=True)
        with TRACE_FILE.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(trace, ensure_ascii=False) + "\n")
