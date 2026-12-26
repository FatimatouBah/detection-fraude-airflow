import os
import psycopg2


def get_conn():
    return psycopg2.connect(
        host=os.getenv("FRAUD_DB_HOST", "postgres"),
        port=int(os.getenv("FRAUD_DB_PORT", "5432")),
        dbname=os.getenv("FRAUD_DB_NAME", "fraud"),
        user=os.getenv("FRAUD_DB_USER", "airflow"),
        password=os.getenv("FRAUD_DB_PASSWORD", "airflow"),
    )
