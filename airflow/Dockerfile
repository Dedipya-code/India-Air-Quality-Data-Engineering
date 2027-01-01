FROM apache/airflow:3.4.1

COPY requirements.txt /tmp/requirements.txt

RUN PYTHON_VERSION="$(python -c 'import sys; print(f"{sys.version_info[0]}.{sys.version_info[1]}")')" \
    && pip install --no-cache-dir \
       "apache-airflow==${AIRFLOW_VERSION}" \
       -r /tmp/requirements.txt \
       --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-${AIRFLOW_VERSION}/constraints-${PYTHON_VERSION}.txt"
