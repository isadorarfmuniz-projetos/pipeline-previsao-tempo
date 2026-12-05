#!/usr/bin/env bash
set -euo pipefail
set -a; source .env; set +a
docker compose run --rm spark /opt/spark/bin/spark-submit \
  --master "local[*]" \
  --conf spark.jars.ivy=/ivy \
  --packages "org.apache.hadoop:hadoop-aws:${HADOOP_AWS_VERSION}" \
  "$@"
