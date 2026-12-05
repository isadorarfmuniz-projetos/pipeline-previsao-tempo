import math

from pyspark.sql import Window
from pyspark.sql import functions as F

CIDADE = "sao_jose_dos_campos"

FEATURES = [
    "temp_max_c",
    "temp_min_c",
    "chuva_mm",
    "vento_max_kmh",
    "temp_max_lag1",
    "temp_max_lag2",
    "temp_max_lag7",
    "temp_max_media3",
    "temp_max_media7",
    "temp_max_media14",
    "chuva_soma7",
    "vento_media7",
    "sen_dia",
    "cos_dia",
]


def criar_features(silver):
    w = Window.partitionBy("cidade").orderBy("data")
    w3 = w.rowsBetween(-2, 0)
    w7 = w.rowsBetween(-6, 0)
    w14 = w.rowsBetween(-13, 0)
    angulo = F.lit(2 * math.pi) * F.dayofyear("data") / F.lit(365.25)

    return (
        silver.select("data", "temp_max_c", "temp_min_c", "chuva_mm", "vento_max_kmh")
        .withColumn("cidade", F.lit(CIDADE))
        .withColumn("n", F.row_number().over(w))
        .withColumn("temp_max_lag1", F.lag("temp_max_c", 1).over(w))
        .withColumn("temp_max_lag2", F.lag("temp_max_c", 2).over(w))
        .withColumn("temp_max_lag7", F.lag("temp_max_c", 7).over(w))
        .withColumn("temp_max_media3", F.avg("temp_max_c").over(w3))
        .withColumn("temp_max_media7", F.avg("temp_max_c").over(w7))
        .withColumn("temp_max_media14", F.avg("temp_max_c").over(w14))
        .withColumn("chuva_soma7", F.sum("chuva_mm").over(w7))
        .withColumn("vento_media7", F.avg("vento_max_kmh").over(w7))
        .withColumn("sen_dia", F.sin(angulo))
        .withColumn("cos_dia", F.cos(angulo))
        .withColumn("alvo_temp_max_c", F.lead("temp_max_c", 1).over(w))
        .where(F.col("n") >= 14)
        .drop("n")
        .withColumn("ano", F.year("data"))
    )
