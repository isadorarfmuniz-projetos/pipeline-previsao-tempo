#!/usr/bin/env bash
# Executa o ciclo diário completo em contêineres, na ordem da futura DAG.
set -euo pipefail
cd "$(dirname "$0")/.."

py()    { echo ">> $1"; docker compose run --rm app python3 "$1"; }
spark() { echo ">> $1"; docker compose run --rm app scripts/spark_submit_app.sh "$1"; }

py    src/extract/extrair_open_meteo.py
py    src/extract/carga_previous_runs.py
spark src/transform/bronze_para_silver_observado.py
spark src/transform/validar_silver_observado.py
spark src/transform/bronze_para_silver_previsao.py
spark src/transform/bronze_para_silver_baseline.py
spark src/transform/silver_para_gold_features.py
spark src/transform/validar_gold_features.py
py    src/ml/treinar_e_prever.py
