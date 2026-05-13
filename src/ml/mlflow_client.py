import mlflow
from pathlib import Path
from typing import Dict, Any


def init_mlflow(tracking_uri: str = None, experiment_name: str = "prueba_ia") -> str:
    if tracking_uri:
        mlflow.set_tracking_uri(tracking_uri)
    experiment = mlflow.get_experiment_by_name(experiment_name)
    if experiment is None:
        experiment_id = mlflow.create_experiment(experiment_name)
    else:
        experiment_id = experiment.experiment_id
    return experiment_id


def log_model_run(
    params: Dict[str, Any],
    metrics: Dict[str, float],
    model,  # Python object
    experiment_id: str,
    run_name: str = "retrain",
    tags: Dict[str, Any] = None,
    artifact_path: str = "sklearn_model",
) -> Dict[str, Any]:
    with mlflow.start_run(run_name=run_name, experiment_id=experiment_id) as run:
        mlflow.log_params(params)
        mlflow.log_metrics(metrics)
        if tags:
            mlflow.set_tags(tags)
        mlflow.sklearn.log_model(model, artifact_path=artifact_path)
        return {
            "run_id": run.info.run_id,
            "experiment_id": run.info.experiment_id,
            "artifact_uri": run.info.artifact_uri,
        }
