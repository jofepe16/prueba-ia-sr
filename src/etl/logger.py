import json
import logging
from datetime import datetime
from pathlib import Path

LOG_DIR = Path(__file__).resolve().parents[2] / "logs"
LOG_DIR.mkdir(exist_ok=True)

class ETLLogger:
    """
    Logger estructurado para el pipeline ETL.
    
    Gestiona dos archivos de log JSON separados:
    1. etl_pipeline.log: Registro de ejecución de cada paso (extracción, transformación, carga)
    2. etl_alerts.log: Alertas y errores de validación de datos
    
    Cada log es una línea JSON con timestamp, detalles y contexto.
    """
    def __init__(self):
        self.pipeline_logger = self._build_logger("etl_pipeline", LOG_DIR / "etl_pipeline.log")
        self.alert_logger = self._build_logger("etl_alerts", LOG_DIR / "etl_alerts.log")

    def _build_logger(self, name, path):
        """
        Construye un logger de archivo para escribir JSON.
        
        Args:
            name: Nombre único del logger
            path: Ruta del archivo de log
            
        Returns:
            Logger configurado en modo INFO sin formato de mensaje
        """
        logger = logging.getLogger(name)
        logger.setLevel(logging.INFO)
        if not logger.handlers:
            handler = logging.FileHandler(path, encoding="utf-8")
            handler.setFormatter(logging.Formatter("%(message)s"))
            logger.addHandler(handler)
        return logger

    def log_step(self, step_name, status, start_time, end_time, rows_in, rows_out, error_message=None, extra=None):
        """
        Registra la ejecución de un paso ETL.
        
        Escribe un registro JSON en etl_pipeline.log con:
        - Timestamp UTC
        - Nombre del paso
        - Estado (success/failed)
        - Tiempos de inicio y fin
        - Duración en segundos
        - Número de filas de entrada y salida
        - Mensaje de error (si aplica)
        - Metadatos adicionales (si aplica)
        
        Args:
            step_name: Nombre del paso (ej: 'extract_clients')
            status: Estado del paso ('success' o 'failed')
            start_time: datetime de inicio de la ejecución
            end_time: datetime de fin de la ejecución
            rows_in: Número de filas de entrada
            rows_out: Número de filas de salida
            error_message: Mensaje de error (opcional)
            extra: Diccionario de metadatos adicionales (opcional)
            
        Returns:
            Diccionario con el payload registrado
        """
        payload = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "step_name": step_name,
            "status": status,
            "start_time": start_time.isoformat() + "Z",
            "end_time": end_time.isoformat() + "Z",
            "duration_seconds": (end_time - start_time).total_seconds(),
            "rows_in": rows_in,
            "rows_out": rows_out,
            "error_message": error_message,
        }
        if extra:
            payload.update(extra)
        self.pipeline_logger.info(json.dumps(payload, ensure_ascii=False))
        return payload

    def alert(self, message, context=None):
        """
        Registra una alerta o evento importante del ETL.
        
        Escribe un registro JSON en etl_alerts.log con:
        - Timestamp UTC
        - Mensaje de alerta
        - Contexto adicional (ej: validación fallida, datos anómalos)
        
        Args:
            message: Mensaje de la alerta (ej: 'Validación de calidad fallida')
            context: Diccionario con contexto adicional (opcional)
            
        Returns:
            Diccionario con el payload registrado
        """
        payload = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "message": message,
            "context": context or {},
        }
        self.alert_logger.info(json.dumps(payload, ensure_ascii=False))
        return payload
