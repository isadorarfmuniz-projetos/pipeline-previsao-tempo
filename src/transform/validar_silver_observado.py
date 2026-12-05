import sys

from pyspark.sql import functions as F

from spark_utils import criar_spark

SILVER = "s3a://datalake/silver/open_meteo/observado"

spark = criar_spark("validar_silver_observado")
df = spark.read.parquet(SILVER)
total = df.count()
falhas = []


def checar(nome, quantidade):
    print(f"{nome}: {quantidade}")
    if quantidade > 0:
        falhas.append(f"{nome}: {quantidade}")


checar("tabela vazia", 1 if total == 0 else 0)
checar("datas duplicadas", total - df.select("data").distinct().count())
checar("temp_max nula", df.where(F.col("temp_max_c").isNull()).count())
checar("temp_min nula", df.where(F.col("temp_min_c").isNull()).count())
checar("chuva nula", df.where(F.col("chuva_mm").isNull()).count())
checar("vento nulo", df.where(F.col("vento_max_kmh").isNull()).count())
checar("temp_max fora de -1 a 40", df.where(~F.col("temp_max_c").between(-1, 40)).count())
checar("temp_min fora de -1 a 40", df.where(~F.col("temp_min_c").between(-1, 40)).count())
checar("temp_min maior que temp_max", df.where(F.col("temp_min_c") > F.col("temp_max_c")).count())
checar("chuva negativa", df.where(F.col("chuva_mm") < 0).count())
checar("vento negativo", df.where(F.col("vento_max_kmh") < 0).count())

limites = df.agg(F.min("data").alias("ini"), F.max("data").alias("fim")).first()
esperado = (limites["fim"] - limites["ini"]).days + 1
checar("dias faltando no intervalo", esperado - total)

spark.stop()

if falhas:
    print("VALIDAÇÃO FALHOU:")
    for falha in falhas:
        print(" -", falha)
    sys.exit(1)
print("VALIDAÇÃO OK")
