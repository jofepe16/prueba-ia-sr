import pickle
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

import mlflow
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer


BASE_DIR = Path(__file__).resolve().parents[2]
MLFLOW_DIR = BASE_DIR / "mlruns"
DATA_DIR = BASE_DIR / "data"
OUTPUT_DB = DATA_DIR / "output" / "customer_transactions.db"
MODEL_DIR = BASE_DIR / "models"
MODEL_DIR.mkdir(exist_ok=True)


def _load_data_from_sqlite(path: Path) -> pd.DataFrame:
    """
    Carga datos de transacciones desde la base de datos SQLite del ETL.
    
    Args:
        path: Ruta a la base de datos SQLite
        
    Returns:
        DataFrame con los datos de transacciones enriquecidas del ETL
    """
    import sqlite3

    conn = sqlite3.connect(path)
    df = pd.read_sql_query("SELECT * FROM customer_transactions", conn)
    conn.close()
    return df


def _prepare_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """
    Prepara el dataset para entrenamiento del modelo.
    
    Realiza las siguientes transformaciones:
    1. Rellena valores nulos de score_credito con la mediana
    2. Rellena valores nulos de segmento con 'desconocido'
    3. Rellena valores nulos de monto con 0.0
    4. Crea variable target 'high_risk': 1 si score < 450 O segmento es 'riesgo_alto', 0 en caso contrario
    
    Args:
        df: DataFrame con datos del ETL
        
    Returns:
        DataFrame transformado listo para entrenamiento
    """
    df = df.copy()
    df["score_credito"] = df["score_credito"].fillna(df["score_credito"].median())
    df["segmento"] = df["segmento"].fillna("desconocido")
    df["monto"] = df["monto"].fillna(0.0)
    df["high_risk"] = ((df["score_credito"] < 450) | (df["segmento"] == "riesgo_alto")).astype(int)
    return df


def _build_pipeline() -> Pipeline:
    """
    Construye el pipeline de scikit-learn para el modelo de clasificación.
    
    Pipeline compuesto por:
    1. ColumnTransformer que procesa features categóricas (One-Hot Encoding) y numéricas (pasthrough)
    2. LogisticRegression con max_iter=200
    
    Features categóricas: segmento, canal
    Features numéricas: monto, score_credito
    
    Returns:
        Pipeline sklearn configurado y listo para fit
    """
    categorical_features = ["segmento", "canal"]
    numeric_features = ["monto", "score_credito"]
    preprocessor = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore"), categorical_features),
            ("num", "passthrough", numeric_features),
        ]
    )
    model = LogisticRegression(max_iter=200)
    return Pipeline(steps=[("preprocessor", preprocessor), ("classifier", model)])


def _configure_mlflow():
    """
    Configura MLflow para usar un tracking local con backend en archivo.
    
    Establece el URI de tracking a un directorio local mlruns/
    
    Returns:
        Módulo mlflow configurado
    """
    mlflow.set_tracking_uri(f"file://{MLFLOW_DIR.resolve()}")
    return mlflow


def _get_latest_model_snapshot(client, model_name: str) -> Optional[Dict[str, Any]]:
    """
    Obtiene la última versión registrada antes de crear una versión nueva.

    Se usa para comparar métricas del reentrenamiento actual contra el modelo
    previamente registrado en MLflow.
    """
    try:
        registered = client.get_registered_model(model_name)
    except mlflow.exceptions.MlflowException:
        return None

    versions = sorted(registered.latest_versions, key=lambda version: int(version.version))
    if not versions:
        return None

    latest = versions[-1]
    run = client.get_run(latest.run_id)
    return {
        "version": latest.version,
        "run_id": latest.run_id,
        "status": latest.status,
        "metrics": {key: float(value) for key, value in run.data.metrics.items()},
    }


def _build_metric_comparison(metrics: Dict[str, float], previous: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Calcula deltas simples contra la versión anterior y genera una recomendación.
    """
    if previous is None:
        return {
            "previous_version": None,
            "previous_run_id": None,
            "accuracy_delta": None,
            "f1_delta": None,
            "recommendation": "baseline",
            "comparison_status": "no_previous_model",
        }

    previous_metrics = previous.get("metrics", {})
    accuracy_delta = metrics.get("accuracy", 0.0) - previous_metrics.get("accuracy", 0.0)
    f1_delta = metrics.get("f1_score", 0.0) - previous_metrics.get("f1_score", 0.0)

    if accuracy_delta < -0.02 or f1_delta < -0.02:
        recommendation = "investigar"
    elif accuracy_delta > 0.02 or f1_delta > 0.02:
        recommendation = "mantener_nueva_version"
    else:
        recommendation = "mantener"

    return {
        "previous_version": previous["version"],
        "previous_run_id": previous["run_id"],
        "accuracy_delta": float(accuracy_delta),
        "f1_delta": float(f1_delta),
        "recommendation": recommendation,
        "comparison_status": "compared",
    }


def retrain_model(output_db_path: Path = OUTPUT_DB, model_name: str = "credit_model") -> Dict[str, Any]:
    """
    Reentrena el modelo de clasificación y lo registra en MLflow.
    
    Proceso:
    1. Carga datos desde la base de datos del ETL
    2. Prepara el dataset (imputación, creación de target)
    3. Divide datos en train (75%) y test (25%) con estratificación
    4. Entrena el pipeline (preprocesamiento + LogisticRegression)
    5. Calcula métricas de evaluación (accuracy, f1, precision, recall)
    6. Registra el modelo en MLflow con parámetros, métricas y artefactos
    7. Registra el modelo en MLflow Model Registry
    
    Args:
        output_db_path: Ruta a la base de datos SQLite del ETL
        model_name: Nombre del modelo para registrar en MLflow
        
    Returns:
        Diccionario con:
            - run_id: ID de la ejecución en MLflow
            - model_name: Nombre del modelo registrado
            - model_version: Versión del modelo en el registro
            - metrics: Diccionario con métricas evaluadas
            - params: Parámetros del modelo
            - artifact_uri: URI del modelo en MLflow
    """
    mlflow = _configure_mlflow()
    experiment = mlflow.set_experiment("prueba_ia")
    experiment_id = experiment.experiment_id
    client = mlflow.tracking.MlflowClient()
    previous_snapshot = _get_latest_model_snapshot(client, model_name)
    raw = _load_data_from_sqlite(output_db_path)
    dataset = _prepare_dataset(raw)
    X = dataset[["monto", "score_credito", "segmento", "canal"]]
    y = dataset["high_risk"]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)
    pipeline = _build_pipeline()
    pipeline.fit(X_train, y_train)

    predictions = pipeline.predict(X_test)
    metrics = {
        "accuracy": float(accuracy_score(y_test, predictions)),
        "f1_score": float(f1_score(y_test, predictions, zero_division=0)),
        "precision": float(precision_score(y_test, predictions, zero_division=0)),
        "recall": float(recall_score(y_test, predictions, zero_division=0)),
    }
    comparison = _build_metric_comparison(metrics, previous_snapshot)

    params = {
        "model_type": "logistic_regression",
        "solver": "lbfgs",
        "max_iter": 200,
    }
    run_name = f"retrain_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
    model_file = MODEL_DIR / f"{model_name}.pkl"
    with open(model_file, "wb") as f:
        pickle.dump(pipeline, f)

    with mlflow.start_run(run_name=run_name, experiment_id=experiment_id):
        mlflow.log_params(params)
        mlflow.log_metrics(metrics)
        mlflow.set_tags(
            {
                "previous_model_version": str(comparison["previous_version"]),
                "previous_run_id": str(comparison["previous_run_id"]),
                "comparison_status": comparison["comparison_status"],
                "accuracy_delta": str(comparison["accuracy_delta"]),
                "f1_delta": str(comparison["f1_delta"]),
                "recommendation": comparison["recommendation"],
            }
        )
        mlflow.log_artifact(str(model_file), artifact_path="model")
        mlflow.sklearn.log_model(pipeline, artifact_path="sklearn_model")
        run_id = mlflow.active_run().info.run_id

    model_uri = f"runs:/{run_id}/sklearn_model"
    try:
        client.get_registered_model(model_name)
    except mlflow.exceptions.MlflowException:
        client.create_registered_model(model_name)

    model_version = client.create_model_version(model_name, model_uri, run_id)
    for tag_name, tag_value in {
        "previous_model_version": comparison["previous_version"],
        "previous_run_id": comparison["previous_run_id"],
        "comparison_status": comparison["comparison_status"],
        "accuracy_delta": comparison["accuracy_delta"],
        "f1_delta": comparison["f1_delta"],
        "recommendation": comparison["recommendation"],
    }.items():
        client.set_model_version_tag(model_name, model_version.version, tag_name, str(tag_value))

    return {
        "run_id": run_id,
        "model_name": model_name,
        "model_version": model_version.version,
        "metrics": metrics,
        "params": params,
        "comparison": comparison,
        "artifact_uri": model_uri,
    }


def fetch_latest_model_status(model_name: str = "credit_model") -> Dict[str, Any]:
    """
    Obtiene el estado y métricas del modelo registrado más reciente en MLflow.
    
    Proceso:
    1. Consulta el MLflow Model Registry para obtener todas las versiones
    2. Prioriza versiones con estado READY (listas para producción)
    3. Obtiene la versión más reciente
    4. Extrae métricas de evaluación de la ejecución asociada
    
    Args:
        model_name: Nombre del modelo registrado en MLflow
        
    Returns:
        Diccionario con:
            - model_name: Nombre del modelo
            - version: Versión actual (string)
            - status: Estado de la versión (ej: 'READY')
            - metrics: Diccionario con métricas (accuracy, f1, etc.)
            - run_id: ID de la ejecución en MLflow
            - last_updated: Timestamp de última actualización
        
        Si no hay versiones, retorna {"model_name": model_name, "status": "no_versions"}
    """
    mlflow = _configure_mlflow()
    client = mlflow.tracking.MlflowClient()
    registered = client.get_registered_model(model_name)
    latest_versions = [v for v in registered.latest_versions if v.status == "READY"]
    if not latest_versions:
        versions = registered.latest_versions
    else:
        versions = latest_versions
    if not versions:
        return {"model_name": model_name, "status": "no_versions"}
    latest = sorted(versions, key=lambda v: int(v.version))[-1]
    run = client.get_run(latest.run_id)
    metrics = run.data.metrics
    return {
        "model_name": model_name,
        "version": latest.version,
        "status": latest.status,
        "metrics": {k: float(v) for k, v in metrics.items()},
        "run_id": latest.run_id,
        "last_updated": latest.last_updated_timestamp,
    }
