from pyspark.sql import functions as F

from features import criar_features
from spark_utils import criar_spark

SILVER = "s3a://datalake/silver/open_meteo/observado"
GOLD = "s3a://datalake/gold/open_meteo/features_diarias"

spark = criar_spark("silver_para_gold_features")

gold = criar_features(spark.read.parquet(SILVER))
gold.write.mode("overwrite").partitionBy("ano").parquet(GOLD)

resultado = spark.read.parquet(GOLD)
print("linhas:", resultado.count())
resultado.orderBy(F.col("data").desc()).select(
    "data", "temp_max_c", "temp_max_lag1", "temp_max_media7", "alvo_temp_max_c"
).show(5)
spark.stop()
