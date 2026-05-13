import json
from pathlib import Path
from typing import Dict, Any, List

from .llm_client import OllamaClient

LOG_PATH = Path(__file__).resolve().parents[2] / "logs" / "etl_pipeline.log"
ALERT_PATH = Path(__file__).resolve().parents[2] / "logs" / "etl_alerts.log"


class ETLMonitorAgent:
    """
    Agente inteligente que monitorea y diagnostica la ejecución del pipeline ETL.
    
    Funcionalidades:
    1. Lee logs JSON del ETL (etl_pipeline.log y etl_alerts.log)
    2. Analiza la última ejecución para identificar pasos fallidos
    3. Detecta cuellos de botella (pasos más lentos)
    4. Identifica alertas de validación de calidad de datos
    5. Genera diagnósticos en lenguaje natural
    
    Datos consultados:
    - logs/etl_pipeline.log: Registro de pasos ejecutados
    - logs/etl_alerts.log: Alertas de validación
    """
    def __init__(self):
        self.log_path = LOG_PATH
        self.alert_path = ALERT_PATH
        self.llm = OllamaClient()

    def _read_json_lines(self, path: Path) -> List[Dict[str, Any]]:
        """
        Lee un archivo de log JSON línea por línea.
        
        Cada línea del archivo es un objeto JSON independiente.
        Ignora líneas que no sean JSON válido.
        
        Args:
            path: Ruta al archivo de log
            
        Returns:
            Lista de diccionarios JSON parseados de cada línea
        """
        if not path.exists():
            return []
        output = []
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                try:
                    output.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        return output

    def diagnose(self, query: str) -> Dict[str, Any]:
        """
        Diagnostica el estado de la última ejecución del ETL.
        
        Análisis realizado:
        1. Extrae los últimos 4 pasos registrados (una ejecución completa)
        2. Identifica pasos que fallaron
        3. Detecta los 2 pasos más lentos (cuellos de botella)
        4. Cuenta alertas de validación
        5. Genera diagnóstico automático basado en resultados
        
        Args:
            query: Pregunta del usuario (ej: '¿qué pasó en la última ejecución del ETL?')
            
        Returns:
            Diccionario con:
                - answer: Diagnóstico en lenguaje natural
                - details: Análisis estructurado con detalles
                - data_sources: Archivos consultados para generar la respuesta
        """
        steps = self._read_json_lines(self.log_path)
        alerts = self._read_json_lines(self.alert_path)
        last_run = steps[-4:] if len(steps) >= 4 else steps
        failed = [step for step in last_run if step.get("status") != "success"]
        bottlenecks = sorted(last_run, key=lambda step: step.get("duration_seconds", 0), reverse=True)[:2]

        answer = {
            "query": query,
            "executed_steps": [step["step_name"] for step in last_run],
            "failed_steps": [step["step_name"] for step in failed],
            "slow_steps": [{"step": step["step_name"], "duration_seconds": step["duration_seconds"]} for step in bottlenecks],
            "alerts": alerts,
            "diagnosis": "El ETL se ejecutó correctamente." if not failed else "Se detectaron fallas en el pipeline.",
        }
        if alerts:
            answer["diagnosis"] = "Se encontraron alertas de calidad de datos."
        llm_answer = self._build_llm_response(answer)
        answer_text = llm_answer or self._build_response(answer)
        return {
            "answer": answer_text,
            "details": answer,
            "data_sources": [str(self.log_path), str(self.alert_path)],
            "generation_mode": "ollama" if llm_answer else "fallback_rules",
        }

    def _build_llm_response(self, payload: Dict[str, Any]) -> str:
        prompt = f"""
Eres un agente de monitoreo de pipelines ETL.
Responde en español, de forma breve y operativa.
Usa únicamente los datos del contexto. No inventes pasos, métricas ni causas.

Pregunta del usuario:
{payload["query"]}

Contexto real del ETL en JSON:
{json.dumps(payload, ensure_ascii=False, indent=2)}

Tu respuesta debe incluir:
- pasos ejecutados;
- fallas, si existen;
- cuellos de botella;
- alertas de calidad;
- recomendación operativa.
"""
        return self.llm.generate(prompt)

    def _build_response(self, payload: Dict[str, Any]) -> str:
        """
        Construye un diagnóstico legible en lenguaje natural.
        
        Genera un párrafo que resuma:
        - Pasos ejecutados
        - Pasos que fallaron (si los hay)
        - Pasos más lentos
        - Número de alertas
        
        Args:
            payload: Diccionario con análisis estructurado
            
        Returns:
            Diagnóstico como texto natural
        """
        if payload["failed_steps"]:
            return (
                f"La última ejecución incluyó los pasos {', '.join(payload['executed_steps'])}. "
                f"Fallaron: {', '.join(payload['failed_steps'])}. "
                f"Los pasos más lentos fueron {', '.join([item['step'] for item in payload['slow_steps']])}. "
                f"Se registraron {len(payload['alerts'])} alertas." 
            )
        return (
            f"La última ejecución incluyó los pasos {', '.join(payload['executed_steps'])}. "
            f"No hubo fallas registradas y el diagnóstico indica que el pipeline finalizó correctamente."
        )
