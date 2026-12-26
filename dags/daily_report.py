"""Rapport quotidien des paiements et fraudes de la veille (chaque matin à 7 h)."""
from datetime import datetime

from airflow.decorators import dag, task


@dag(dag_id="daily_report", schedule="0 7 * * *", start_date=datetime(2026, 1, 1),
     catchup=False, tags=["fraude"])
def daily_report():
    @task
    def report():
        from fraud.report import send_daily_report
        r = send_daily_report()
        return {"jour": str(r["day"]), "paiements": r["n"], "fraudes": r["n_fraud"]}

    report()


daily_report()
