import os

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from src.transform.spark_utils import criar_spark

VARIAVEIS = [
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "wind_speed_10m_max",
]
spark = criar_spark("bronze_para_silver_observado")
# spark = (
#     SparkSession.builder.appName("bronze_para_silver_observado")
#     .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
#     .config("spark.hadoop.fs.s3a.endpoint", os.environ["MINIO_ENDPOINT"])
#     .config("spark.hadoop.fs.s3a.endpoint.region", "us-east-1")
#     .config("spark.hadoop.fs.s3a.access.key", os.environ["MINIO_ROOT_USER"])
#     .config("spark.hadoop.fs.s3a.secret.key", os.environ["MINIO_ROOT_PASSWORD"])
#     .config("spark.hadoop.fs.s3a.path.style.access", "true")
#     .config("spark.hadoop.fs.s3a.connection.ssl.enabled", "false")
#     .config("spark.sql.sources.partitionOverwriteMode", "dynamic")
#     .getOrCreate()
# )

bronze = "s3a://datalake/bronze/open_meteo/archive/ano=*/resposta.json"
silver = "s3a://datalake/silver/open_meteo/observado"

bruto = spark.read.option("multiLine", True).json(bronze)

linhas = bruto.select(F.explode(F.arrays_zip("daily.time", *[f"daily.{v}" for v in VARIAVEIS])).alias("r"))

observado = (
    linhas.select(
        F.to_date("r.time").alias("data"),
        F.col("r.temperature_2m_max").cast("double").alias("temp_max_c"),
        F.col("r.temperature_2m_min").cast("double").alias("temp_min_c"),
        F.col("r.precipitation_sum").cast("double").alias("chuva_mm"),
        F.col("r.wind_speed_10m_max").cast("double").alias("vento_max_kmh"),
    )
    .where(F.col("data").isNotNull())
    .dropDuplicates(["data"])
    .withColumn("fonte", F.lit("archive"))
    .withColumn("ano", F.year("data"))
)

observado.write.mode("overwrite").partitionBy("ano").parquet(silver)

resultado = spark.read.parquet(silver)
total = resultado.count()
print("linhas:", total)
print("dias distintos:", resultado.select("data").distinct().count())
resultado.agg(F.min("data"), F.max("data")).show()
resultado.select(
    *[F.sum(F.col(c).isNull().cast("int")).alias(f"nulos_{c}") for c in ["temp_max_c", "temp_min_c", "chuva_mm", "vento_max_kmh"]]
).show()
spark.stop()
