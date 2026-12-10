"""Carrega o dataset de modelagem do MinIO (gold + baseline da Open-Meteo) via DuckDB."""
import os

import duckdb
from dotenv import load_dotenv

load_dotenv()

GOLD = "s3://datalake/gold/open_meteo/features_diarias/*/*.parquet"
BASELINE = "s3://datalake/silver/open_meteo/baseline_previous_day1/*/*.parquet"


def conectar():
    endpoint = os.getenv("MINIO_ENDPOINT", "http://localhost:9000").replace("http://", "")
    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs;")
    con.execute(
        f"""
        CREATE OR REPLACE SECRET minio (
            TYPE s3, PROVIDER config,
            KEY_ID '{os.environ["MINIO_ROOT_USER"]}',
            SECRET '{os.environ["MINIO_ROOT_PASSWORD"]}',
            REGION 'us-east-1', ENDPOINT '{endpoint}',
            URL_STYLE 'path', USE_SSL false
        )
        """
    )
    return con


def carregar_dataset():
    """Uma linha por dia D: features de D, alvo (máxima de D+1) e a previsão
    da Open-Meteo feita em D para D+1 (baseline_openmeteo)."""
    con = conectar()
    return con.execute(
        f"""
        SELECT
            f.*,
            CAST(f.data AS DATE) + 1 AS data_alvo,
            b.temp_max_prevista_d1_c AS baseline_openmeteo
        FROM read_parquet('{GOLD}', hive_partitioning = true) f
        LEFT JOIN read_parquet('{BASELINE}', hive_partitioning = true) b
          ON b.data = CAST(f.data AS DATE) + 1
        ORDER BY f.data
        """
    ).df()


PREVISAO = "s3://datalake/silver/open_meteo/previsao/*/*.parquet"


def previsao_openmeteo(data_alvo):
    """Previsão mais recente da Open-Meteo para a máxima de `data_alvo` (ou None)."""
    con = conectar()
    linha = con.execute(
        f"""
        SELECT temp_max_prevista_c
        FROM read_parquet('{PREVISAO}', hive_partitioning = true)
        WHERE data_alvo = ?
        ORDER BY data_execucao DESC
        LIMIT 1
        """,
        [data_alvo],
    ).fetchone()
    return float(linha[0]) if linha else None
