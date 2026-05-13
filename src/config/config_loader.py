import pandas as pd
import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List


LOG_DIR = Path(__file__).resolve().parents[2] / "logs"
CONFIG_ALERTS_LOG = LOG_DIR / "config_alerts.log"


@dataclass
class ModelConfig:
    """
    Configuración de parámetros del modelo cargada desde Excel.
    
    Atributos:
        thresholds: Diccionario con parámetros de tipo float e int
        segment_map: Diccionario con mapeos de segmentos a niveles de riesgo
        cutoff_dates: Diccionario con fechas de corte para segmentación
        raw: Datos crudos originales de la configuración
    """
    thresholds: Dict[str, float]
    segment_map: Dict[str, Dict[str, str]]
    cutoff_dates: Dict[str, str]
    raw: Dict[str, Any]
    alerts: List[str]


def _log_config_alert(message: str, context: Dict[str, Any]) -> None:
    LOG_DIR.mkdir(exist_ok=True)
    payload = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "message": message,
        "context": context,
    }
    with CONFIG_ALERTS_LOG.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")


def load_config(path: Path) -> ModelConfig:
    """
    Carga y valida la configuración de parámetros desde un archivo Excel.
    
    El archivo debe tener columnas: key, value, type, min, max, description
    
    Tipos soportados:
    - float: Parámetro numérico con validación de rango [min, max]
    - int: Parámetro entero con validación de rango
    - mapping: Mapeo de cadenas separadas por ';' en formato 'key:value'
    - date: Fecha en formato string
    - otros: Se guardan como strings en 'raw'
    
    Validaciones:
    - Verifica que el esquema del Excel sea correcto
    - Valida que los valores numéricos estén dentro del rango [min, max]
    - Registra alertas y lanza excepción si hay valores fuera de rango
    
    Args:
        path: Ruta al archivo Excel (.xlsx) con la configuración
        
    Returns:
        Objeto ModelConfig con parámetros cargados y validados
        
    Raises:
        ValueError: Si el esquema es inválido o hay parámetros fuera de rango
    """
    df = pd.read_excel(path, engine="openpyxl")
    expected_columns = {"key", "value", "type", "min", "max", "description"}
    if set(df.columns) != expected_columns:
        raise ValueError(f"Esquema inválido para {path.name}, se esperaban columnas {expected_columns}")

    raw = {}
    thresholds = {}
    segment_map = {}
    cutoff_dates = {}
    alerts = []

    for _, row in df.iterrows():
        key = str(row["key"]).strip()
        value = row["value"]
        type_name = str(row["type"]).strip().lower()
        min_value = row["min"]
        max_value = row["max"]

        raw[key] = value
        if type_name == "float":
            value = float(value)
            if not pd.isna(min_value) and value < float(min_value):
                alerts.append(f"{key} debajo del mínimo {min_value}")
            if not pd.isna(max_value) and value > float(max_value):
                alerts.append(f"{key} sobre el máximo {max_value}")
            thresholds[key] = value
        elif type_name == "int":
            value = int(value)
            if not pd.isna(min_value) and value < int(min_value):
                alerts.append(f"{key} debajo del mínimo {min_value}")
            if not pd.isna(max_value) and value > int(max_value):
                alerts.append(f"{key} sobre el máximo {max_value}")
            thresholds[key] = value
        elif type_name == "mapping":
            try:
                mapping = dict(item.split(":") for item in str(value).split(";"))
            except Exception:
                mapping = {}
            segment_map[key] = mapping
        elif type_name == "date":
            cutoff_dates[key] = str(value)
        else:
            raw[key] = value

    if alerts:
        _log_config_alert("Validación de configuración fallida", {"path": str(path), "issues": alerts})
        raise ValueError("; ".join(alerts))

    return ModelConfig(
        thresholds=thresholds,
        segment_map=segment_map,
        cutoff_dates=cutoff_dates,
        raw=raw,
        alerts=alerts,
    )
