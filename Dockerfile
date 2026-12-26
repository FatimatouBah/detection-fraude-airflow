FROM apache/airflow:2.9.3-python3.11
RUN pip install --no-cache-dir scikit-learn==1.5.2 joblib psycopg2-binary requests mlflow-skinny==2.16.2
