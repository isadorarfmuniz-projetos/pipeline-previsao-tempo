from pyspark.sql import Window
from pyspark.sql import functions as F

from spark_utils import criar_spark

VARIAVEIS = [
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "wind_speed_10m_max",
]

BRONZE_ARCHIVE = "s3a://datalake/bronze/open_meteo/archive/ano=*/resposta.json"
BRONZE_FORECAST = "s3a://datalake/bronze/open_meteo/forecast/data_execucao=*/resposta.json"
SILVER = "s3a://datalake/silver/open_meteo/observado"

spark = criar_spark("bronze_para_silver_observado")


def explodir(bruto, com_arquivo=False):
    zip_dias = F.arrays_zip("daily.time", *[f"daily.{v}" for v in VARIAVEIS])
    colunas = [F.explode(zip_dias).alias("r")]
    if com_arquivo:
        colunas.append(F.col("_metadata.file_path").alias("arquivo"))
    saida = [
        F.to_date("r.time").alias("data"),
        F.col("r.temperature_2m_max").cast("double").alias("temp_max_c"),
        F.col("r.temperature_2m_min").cast("double").alias("temp_min_c"),
        F.col("r.precipitation_sum").cast("double").alias("chuva_mm"),
        F.col("r.wind_speed_10m_max").cast("double").alias("vento_max_kmh"),
    ]
    if com_arquivo:
        saida.append(F.col("arquivo"))
    return bruto.select(*colunas).select(*saida).where(F.col("data").isNotNull())


# histórico: o archive tem prioridade
archive = (
    explodir(spark.read.option("multiLine", True).json(BRONZE_ARCHIVE))
    .dropDuplicates(["data"])
    .withColumn("fonte", F.lit("archive"))
)

# dias recentes: forecast, só dias completos (anteriores à data da execução)
forecast = explodir(spark.read.option("multiLine", True).json(BRONZE_FORECAST), com_arquivo=True)
forecast = forecast.withColumn(
    "data_execucao",
    F.to_date(F.regexp_extract("arquivo", r"data_execucao=(\d{4}-\d{2}-\d{2})", 1)),
).drop("arquivo")

mais_recente = Window.partitionBy("data").orderBy(F.col("data_execucao").desc())
recente = (
    forecast.where(F.col("data") < F.col("data_execucao"))
    .where(F.col("temp_max_c").isNotNull())
    .withColumn("rn", F.row_number().over(mais_recente))
    .where(F.col("rn") == 1)
    .drop("rn", "data_execucao")
    .join(archive.select("data"), "data", "left_anti")
    .withColumn("fonte", F.lit("forecast"))
)

observado = archive.unionByName(recente).withColumn("ano", F.year("data"))
observado.write.mode("overwrite").partitionBy("ano").parquet(SILVER)

resultado = spark.read.parquet(SILVER)
print("linhas:", resultado.count())
resultado.groupBy("fonte").agg(
    F.count("*").alias("dias"), F.min("data").alias("inicio"), F.max("data").alias("fim")
).show()

spark.stop()