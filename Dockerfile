FROM spark:4.3.0-java21-python3
USER root

RUN python3 -m pip install --no-cache-dir \
    requests boto3 pandas scikit-learn "mlflow==3.18.1" duckdb \
    "psycopg[binary]" python-dotenv pytest

WORKDIR /app
COPY src ./src
COPY sql ./sql
COPY scripts ./scripts
RUN chmod +x scripts/*.sh
