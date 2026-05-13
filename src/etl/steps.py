from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

import pandas as pd

@dataclass
class StepResult:
    """
    Resultado de la ejecución de un paso ETL.
    
    Atributos:
        name: Nombre del paso ETL ejecutado
        status: Estado de ejecución ('success' o 'failed')
        start_time: Hora de inicio de la ejecución
        end_time: Hora de fin de la ejecución
        rows_in: Número de filas de entrada
        rows_out: Número de filas de salida
        error_message: Mensaje de error si la ejecución falló (opcional)
        metadata: Metadatos adicionales (opcional)
    """
    name: str
    status: str
    start_time: datetime
    end_time: datetime
    rows_in: int
    rows_out: int
    error_message: Optional[str] = None
    metadata: Dict = None


def extract_clients(excel_path: Path) -> pd.DataFrame:
    """
    Extrae datos de clientes desde un archivo Excel.
    
    Args:
        excel_path: Ruta al archivo .xlsx con los datos de clientes
        
    Returns:
        DataFrame con los datos de clientes (id, nombre, segmento, fecha_alta, score_credito)
    """
    df = pd.read_excel(excel_path, engine="openpyxl")
    return df


def extract_transactions(csv_path: Path) -> pd.DataFrame:
    """
    Extrae datos de transacciones desde un archivo CSV.
    
    Args:
        csv_path: Ruta al archivo .csv con los datos de transacciones
        
    Returns:
        DataFrame con los datos de transacciones (id_cliente, monto, fecha, canal)
    """
    df = pd.read_csv(csv_path)
    return df


def validate_quality(df: pd.DataFrame, step_label: str, logger=None):
    """
    Valida la calidad de datos detectando problemas comunes.
    
    Realiza dos validaciones:
    1. Detecta campos con más del 30% de valores nulos
    2. Detecta campos de texto con valores demasiado largos (>1000 caracteres)
    
    Args:
        df: DataFrame a validar
        step_label: Etiqueta del paso para identificación en logs
        logger: Logger opcional para registrar alertas
        
    Returns:
        Lista de problemas encontrados (strings)
    """
    issues = []
    null_ratio = df.isna().mean().max()
    if null_ratio > 0.3:
        issues.append(f"Al menos un campo tiene más del 30% de valores nulos ({null_ratio:.0%})")
    for col in df.select_dtypes(include=["object"]).columns:
        if df[col].str.len().max() > 1000:
            issues.append(f"Campo {col} demasiado largo en texto")
    if issues and logger:
        logger.alert("Validación de calidad fallida", {"step": step_label, "issues": issues})
    return issues


def transform_data(clients_df: pd.DataFrame, trans_df: pd.DataFrame, logger=None) -> pd.DataFrame:
    """
    Transforma y limpia datos de clientes y transacciones.
    
    Realiza las siguientes transformaciones:
    1. Normaliza nombres de columnas (minúsculas, sin espacios)
    2. Convierte fechas a formato datetime
    3. Convierte montos y scores a números
    4. Elimina registros con campos clave nulos
    5. Elimina transacciones con monto negativo
    6. Merge izquierdo de transacciones con clientes
    7. Rellena segmentos desconocidos
    8. Valida calidad de datos (opcional)
    
    Args:
        clients_df: DataFrame con datos de clientes
        trans_df: DataFrame con datos de transacciones
        logger: Logger opcional para registrar alertas de validación
        
    Returns:
        DataFrame transformado con transacciones enriquecidas con datos de clientes
    """
    clients = clients_df.copy()
    transactions = trans_df.copy()

    clients.columns = [c.strip().lower() for c in clients.columns]
    transactions.columns = [c.strip().lower() for c in transactions.columns]

    clients["fecha_alta"] = pd.to_datetime(clients["fecha_alta"], errors="coerce")
    transactions["fecha"] = pd.to_datetime(transactions["fecha"], errors="coerce")
    clients["score_credito"] = pd.to_numeric(clients["score_credito"], errors="coerce")
    transactions["monto"] = pd.to_numeric(transactions["monto"], errors="coerce")

    clients = clients.dropna(subset=["id", "nombre"])
    transactions = transactions.dropna(subset=["id_cliente", "monto", "fecha"])

    transactions = transactions[transactions["monto"] >= 0]

    merged = transactions.merge(clients, left_on="id_cliente", right_on="id", how="left", suffixes=("", "_cliente"))
    merged["segmento"] = merged["segmento"].fillna("desconocido")

    if logger:
        validate_quality(clients, "clients_quality", logger)
        validate_quality(transactions, "transactions_quality", logger)

    result = merged[
        ["id_cliente", "monto", "fecha", "canal", "id", "nombre", "segmento", "fecha_alta", "score_credito"]
    ].rename(columns={"id_cliente": "cliente_id", "id": "cliente_id_original"})

    return result


def load_data(df: pd.DataFrame, output_path: Path, output_format: str = "sqlite") -> int:
    """
    Carga datos transformados en la base de datos de salida.
    
    Soporta dos formatos de salida:
    - sqlite: Base de datos SQLite con tabla 'customer_transactions'
    - parquet: Archivo Apache Parquet
    
    Args:
        df: DataFrame a cargar
        output_path: Ruta de salida del archivo o base de datos
        output_format: Formato de salida ('sqlite' o 'parquet', por defecto 'sqlite')
        
    Returns:
        Número de filas cargadas
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_format == "parquet":
        df.to_parquet(output_path, index=False)
    else:
        import sqlite3

        conn = sqlite3.connect(output_path)
        df.to_sql("customer_transactions", conn, if_exists="replace", index=False)
        conn.close()
    return len(df)
