from pyspark.sql import functions as F

from bronze_utils import explodir
from spark_utils import criar_spark

BRONZE = "s3a://datalake/bronze/open_meteo/forecast/data_execucao=*/resposta.json"
SILVER = "s3a://datalake/silver/open_meteo/previsao"

spark = criar_spark("bronze_para_silver_previsao")

bruto = spark.read.option("multiLine", True).json(BRONZE)

previsao = (
    explodir(bruto, com_arquivo=True)
    .withColumn(
        "data_execucao",
        F.to_date(F.regexp_extract("arquivo", r"data_execucao=(\d{4}-\d{2}-\d{2})", 1)),
    )
    .drop("arquivo")
    .where(F.col("data") >= F.col("data_execucao"))
    .withColumnRenamed("data", "data_alvo")
    .withColumn("dias_a_frente", F.datediff("data_alvo", "data_execucao"))
    .withColumnRenamed("temp_max_c", "temp_max_prevista_c")
    .withColumnRenamed("temp_min_c", "temp_min_prevista_c")
    .withColumnRenamed("chuva_mm", "chuva_prevista_mm")
    .withColumnRenamed("vento_max_kmh", "vento_max_previsto_kmh")
    .withColumn("ano", F.year("data_execucao"))
)

previsao.write.mode("overwrite").partitionBy("ano").parquet(SILVER)

resultado = spark.read.parquet(SILVER)
total = resultado.count()
distintos = resultado.select("data_execucao", "data_alvo").distinct().count()
print("linhas:", total, "| duplicadas:", total - distintos)
resultado.groupBy("dias_a_frente").count().orderBy("dias_a_frente").show()
resultado.orderBy("data_execucao", "data_alvo").select(
    "data_execucao", "data_alvo", "dias_a_frente", "temp_max_prevista_c"
).show(10)
spark.stop()
