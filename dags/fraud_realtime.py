"""Pipeline temps réel : API -> prédiction -> PostgreSQL -> alerte e-mail (chaque minute)."""
from datetime import datetime, timedelta

from airflow.decorators import dag, task


@dag(dag_id="fraud_realtime", schedule="* * * * *", start_date=datetime(2026, 1, 1),
     catchup=False, max_active_runs=1,
     default_args={"retries": 2, "retry_delay": timedelta(seconds=10)},
     tags=["fraude"])
def fraud_realtime():
    @task
    def extract() -> str:
        from fraud.api import fetch_transactions
        return fetch_transactions().to_json(orient="split")

    @task
    def predict_and_store(payload: str) -> dict:
        import io
        import pandas as pd
        from fraud.scoring import score_and_store
        return score_and_store(pd.read_json(io.StringIO(payload), orient="split",
                                            convert_dates=False, dtype=False))

    @task
    def notify(summary: dict) -> int:
        from fraud.notify import notify_pending_frauds
        return notify_pending_frauds()

    notify(predict_and_store(extract()))


fraud_realtime()
