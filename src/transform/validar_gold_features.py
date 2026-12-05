import math
import sys
from datetime import timedelta

from pyspark.sql import functions as F

from features import FEATURES, criar_features
from spark_utils import criar_spark

SILVER = "s3a://datalake/silver/open_meteo/observado"
GOLD = "s3a://datalake/gold/open_meteo/features_diarias"

spark = criar_spark("validar_gold_features")
silver = spark.read.parquet(SILVER)
gold = spark.read.parquet(GOLD)
falhas = []

# 1. o alvo de D é a máxima de D+1
proximo = silver.select(F.date_sub("data", 1).alias("data"), F.col("temp_max_c").alias("proximo"))
erradas = (
    gold.join(proximo, "data", "left")
    .where(F.col("alvo_temp_max_c").isNotNull() & (F.col("alvo_temp_max_c") != F.col("proximo")))
    .count()
)
print("linhas com alvo errado:", erradas)
if erradas:
    falhas.append(f"alvo errado em {erradas} linhas")

# 2. só a última linha pode ficar sem alvo
sem_alvo = gold.where(F.col("alvo_temp_max_c").isNull()).count()
print("linhas sem alvo (esperado 1):", sem_alvo)
if sem_alvo != 1:
    falhas.append(f"linhas sem alvo: {sem_alvo}")

# 3. apagar os dados futuros não pode mudar as features de um dia
ultimo = silver.agg(F.max("data")).first()[0]
for dias in (30, 90, 200):
    corte = ultimo - timedelta(days=dias)
    truncado = criar_features(silver.where(F.col("data") <= F.lit(corte)))
    a = truncado.where(F.col("data") == F.lit(corte)).select(*FEATURES).first()
    b = gold.where(F.col("data") == F.lit(corte)).select(*FEATURES).first()
    if a is None or b is None:
        falhas.append(f"sem linha no corte {corte}")
        continue
    diferentes = [c for c in FEATURES if not math.isclose(a[c], b[c], rel_tol=1e-9, abs_tol=1e-9)]
    print(f"corte {corte}: features diferentes = {diferentes}")
    if diferentes:
        falhas.append(f"vazamento no corte {corte}: {diferentes}")

spark.stop()

if falhas:
    print("TESTE FALHOU:")
    for falha in falhas:
        print(" -", falha)
    sys.exit(1)
print("TESTE ANTI-VAZAMENTO OK")
