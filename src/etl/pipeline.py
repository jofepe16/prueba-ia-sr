from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any

from .logger import ETLLogger
from .steps import extract_clients, extract_transactions, transform_data, load_data

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
OUTPUT_DIR = Path(__file__).resolve().parents[2] / "data" / "output"


def run_etl(
    clients_path: Path = DATA_DIR / "clients.xlsx",
    transactions_path: Path = DATA_DIR / "transacciones.csv",
    output_path: Path = OUTPUT_DIR / "customer_transactions.db",
    output_format: str = "sqlite",
    abort_on_failure: bool = True,
) -> Dict[str, Any]:
    """
    Ejecuta el pipeline ETL completo de forma orquestada.
    
    Ejecuta los cuatro pasos del ETL en secuencia:
    1. Extracción de clientes (Excel)
    2. Extracción de transacciones (CSV)
    3. Transformación y limpieza de datos
    4. Carga de datos en la base de datos destino
    
    Cada paso registra logs con timestamp, estado, número de filas y errores.
    Si un paso falla y abort_on_failure=True, detiene la ejecución.
    
    Args:
        clients_path: Ruta al archivo Excel de clientes
        transactions_path: Ruta al archivo CSV de transacciones
        output_path: Ruta de salida para la base de datos
        output_format: Formato de salida ('sqlite' o 'parquet')
        abort_on_failure: Si True, detiene en el primer fallo; si False, continúa
        
    Returns:
        Diccionario con lista de resultados por paso, estado general y timestamp
    """
    logger = ETLLogger()
    steps = []
    results: List[Dict[str, Any]] = []
    last_df = None

    try:
        start = datetime.utcnow()
        clients_df = extract_clients(clients_path)
        end = datetime.utcnow()
        results.append(logger.log_step("extract_clients", "success", start, end, len(clients_df), len(clients_df)))
        last_df = clients_df
    except Exception as exc:
        end = datetime.utcnow()
        results.append(logger.log_step("extract_clients", "failed", start, end, 0, 0, str(exc)))
        logger.alert("Extracción de clientes fallida", {"error": str(exc)})
        if abort_on_failure:
            return summarize(results)

    try:
        start = datetime.utcnow()
        trans_df = extract_transactions(transactions_path)
        end = datetime.utcnow()
        results.append(logger.log_step("extract_transactions", "success", start, end, len(trans_df), len(trans_df)))
    except Exception as exc:
        end = datetime.utcnow()
        results.append(logger.log_step("extract_transactions", "failed", start, end, 0, 0, str(exc)))
        logger.alert("Extracción de transacciones fallida", {"error": str(exc)})
        if abort_on_failure:
            return summarize(results)

    try:
        start = datetime.utcnow()
        transformed = transform_data(clients_df, trans_df, logger=logger)
        end = datetime.utcnow()
        results.append(logger.log_step("transform_data", "success", start, end, len(clients_df) + len(trans_df), len(transformed)))
        last_df = transformed
    except Exception as exc:
        end = datetime.utcnow()
        results.append(logger.log_step("transform_data", "failed", start, end, len(clients_df) if locals().get('clients_df') is not None else 0, 0, str(exc)))
        logger.alert("Transformación fallida", {"error": str(exc)})
        if abort_on_failure:
            return summarize(results)

    try:
        start = datetime.utcnow()
        rows = load_data(last_df, output_path, output_format=output_format)
        end = datetime.utcnow()
        results.append(logger.log_step("load_data", "success", start, end, len(last_df), rows))
    except Exception as exc:
        end = datetime.utcnow()
        results.append(logger.log_step("load_data", "failed", start, end, len(last_df) if last_df is not None else 0, 0, str(exc)))
        logger.alert("Carga de datos fallida", {"error": str(exc)})
        if abort_on_failure:
            return summarize(results)

    return summarize(results)


def summarize(steps: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Genera un resumen de la ejecución del pipeline ETL.
    
    Args:
        steps: Lista de resultados de los pasos ejecutados
        
    Returns:
        Diccionario con:
            - steps: Lista de resultados detallados
            - success: Booleano indicando si todos los pasos fueron exitosos
            - timestamp: Marca de tiempo UTC de la ejecución
    """
    return {
        "steps": steps,
        "success": all(step["status"] == "success" for step in steps),
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }
