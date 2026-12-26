"""Prédiction + stockage des transactions dans PostgreSQL."""
import os

import joblib
import pandas as pd
from psycopg2.extras import execute_values

from .db import get_conn
from .features import build_features, transaction_time

MODEL_PATH = os.getenv("MODEL_PATH", "/opt/airflow/model/model.joblib")

COLS = ["trans_num", "trans_time", "cc_num", "merchant", "category", "amt", "city",
        "state", "lat", "long", "merch_lat", "merch_long", "fraud_proba",
        "is_fraud_pred", "is_fraud_true"]


def load_model(path: str = MODEL_PATH):
    bundle = joblib.load(path)
    return bundle["model"], bundle["threshold"]


def score_and_store(df: pd.DataFrame, model=None, threshold=None) -> dict:
    """Note les transactions et les insère (sans doublon). Renvoie un résumé."""
    if df.empty:
        return {"received": 0, "inserted": 0, "frauds": 0}
    if model is None:
        model, threshold = load_model()
    proba = model.predict_proba(build_features(df))[:, 1]
    rows = []
    for i, (_, r) in enumerate(df.iterrows()):
        rows.append((
            r["trans_num"], transaction_time(df).iloc[i].to_pydatetime(),
            str(r["cc_num"]), r["merchant"], r["category"], float(r["amt"]),
            r["city"], r["state"], float(r["lat"]), float(r["long"]),
            float(r["merch_lat"]), float(r["merch_long"]), float(proba[i]),
            bool(proba[i] >= threshold),
            bool(r["is_fraud"]) if "is_fraud" in df.columns else None,
        ))
    sql = (f"INSERT INTO transactions ({','.join(COLS)}) VALUES %s "
           "ON CONFLICT (trans_num) DO NOTHING RETURNING is_fraud_pred")
    with get_conn() as conn, conn.cursor() as cur:
        res = execute_values(cur, sql, rows, fetch=True)
    return {"received": len(rows), "inserted": len(res),
            "frauds": sum(1 for x in res if x[0])}
