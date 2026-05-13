import pandas as pd
from pathlib import Path

data_dir = Path(__file__).resolve().parents[1] / 'data'
config_dir = Path(__file__).resolve().parents[1] / 'config'
data_dir.mkdir(exist_ok=True)
config_dir.mkdir(exist_ok=True)

clients = pd.DataFrame([
    {'id': 1, 'nombre': 'Ana Pérez', 'segmento': 'premium', 'fecha_alta': '2023-01-10', 'score_credito': 780},
    {'id': 2, 'nombre': 'Luis Gómez', 'segmento': 'estándar', 'fecha_alta': '2022-08-05', 'score_credito': 610},
    {'id': 3, 'nombre': 'María López', 'segmento': 'riesgo_alto', 'fecha_alta': '2021-12-01', 'score_credito': 320},
    {'id': 4, 'nombre': 'José Díaz', 'segmento': 'estándar', 'fecha_alta': '2023-02-15', 'score_credito': '450 '},
    {'id': 5, 'nombre': 'Carlos Ruiz', 'segmento': 'riesgo_alto', 'fecha_alta': '2024-01-12', 'score_credito': 900},
])
clients.to_excel(data_dir / 'clients.xlsx', index=False)

transactions = pd.DataFrame([
    {'id_cliente': 1, 'monto': 1200.5, 'fecha': '2024-04-01', 'canal': 'online'},
    {'id_cliente': 2, 'monto': 84.0, 'fecha': '2024-03-15', 'canal': 'sucursal'},
    {'id_cliente': 3, 'monto': 150.0, 'fecha': '2024-02-20', 'canal': 'callcenter'},
    {'id_cliente': 4, 'monto': 540.0, 'fecha': '2024-04-15', 'canal': 'online'},
    {'id_cliente': 5, 'monto': 45.0, 'fecha': '2024-04-20', 'canal': 'online'},
    {'id_cliente': 99, 'monto': 100.0, 'fecha': '2024-03-01', 'canal': 'online'},
])
transactions.to_csv(data_dir / 'transacciones.csv', index=False)

config = pd.DataFrame([
    {'key': 'threshold_score_low', 'value': '450', 'type': 'float', 'min': '300', 'max': '600', 'description': 'Puntuación de crédito mínima aceptable'},
    {'key': 'threshold_amount_high', 'value': '1000', 'type': 'float', 'min': '0', 'max': '10000', 'description': 'Monto máximo de transacción de monitorización'},
    {'key': 'segment_mapping', 'value': 'premium:alto;estándar:medio;riesgo_alto:bajo', 'type': 'mapping', 'min': '', 'max': '', 'description': 'Mapeo de segmentos para lógica de riesgo'},
    {'key': 'cutoff_date', 'value': '2024-01-01', 'type': 'date', 'min': '', 'max': '', 'description': 'Fecha de corte para segmentación temporal'},
])
config.to_excel(config_dir / 'parametros_modelo.xlsx', index=False)

print('created', (data_dir / 'clients.xlsx').exists(), (data_dir / 'transacciones.csv').exists(), (config_dir / 'parametros_modelo.xlsx').exists())
