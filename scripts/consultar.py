import os
import sys

import duckdb
from dotenv import load_dotenv

load_dotenv()

endpoint = os.getenv("MINIO_ENDPOINT", "http://localhost:9000").replace("http://", "")

con = duckdb.connect()
con.execute("INSTALL httpfs; LOAD httpfs;")
con.execute(
    f"""
    CREATE OR REPLACE SECRET minio (
        TYPE s3,
        PROVIDER config,
        KEY_ID '{os.environ["MINIO_ROOT_USER"]}',
        SECRET '{os.environ["MINIO_ROOT_PASSWORD"]}',
        REGION 'us-east-1',
        ENDPOINT '{endpoint}',
        URL_STYLE 'path',
        USE_SSL false
    )
    """
)

TABELAS = {
    "observado": "s3://datalake/silver/open_meteo/observado/*/*.parquet",
    "previsao": "s3://datalake/silver/open_meteo/previsao/*/*.parquet",
    "features_diarias": "s3://datalake/gold/open_meteo/features_diarias/*/*.parquet",
}
for nome, caminho in TABELAS.items():
    con.execute(
        f"CREATE VIEW {nome} AS SELECT * FROM read_parquet('{caminho}', hive_partitioning = true)"
    )

if len(sys.argv) < 2:
    print("Uso: python scripts/consultar.py \"SELECT ...\"")
    print("Tabelas:", ", ".join(TABELAS))
    sys.exit(0)

print(con.execute(sys.argv[1]).df().to_string(index=False))
