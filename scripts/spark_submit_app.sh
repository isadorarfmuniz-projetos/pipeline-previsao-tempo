#!/usr/bin/env bash
# Roda um job Spark dentro da imagem do projeto (usado pelo Compose e, depois, pelo Airflow).
set -euo pipefail
exec /opt/spark/bin/spark-submit --master "local[*]" \
  --conf spark.jars.ivy=/ivy \
  --packages "org.apache.hadoop:hadoop-aws:${HADOOP_AWS_VERSION}" "$@"
