"""Run the existing India air quality scripts: ingest, clean, load."""

from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import dag

SRC = "/opt/project/src"


@dag(
    dag_id="india_air_quality_pipeline",
    schedule=None,
    start_date=datetime(2024, 11, 1),
    catchup=False,
    max_active_runs=1,
    default_args={
        "retries": 2,
        "retry_delay": timedelta(minutes=5),
    },
    tags=["air-quality"],
)
def india_air_quality_pipeline():

    ingest = BashOperator(
        task_id="ingest_measurements",
        bash_command=f"cd /opt/project && python {SRC}/ingestion/fetch_measurements.py",
        execution_timeout=timedelta(minutes=10),
    )

    clean = BashOperator(
        task_id="clean_measurements",
        bash_command=f"cd /opt/project && python {SRC}/transformation/clean_measurements.py",
        execution_timeout=timedelta(minutes=10),
    )

    load = BashOperator(
        task_id="load_to_postgres",
        bash_command=f"cd /opt/project && python {SRC}/database/load_to_postgres.py",
        execution_timeout=timedelta(minutes=10),
    )

    ingest >> clean >> load


india_air_quality_pipeline()