"""Bronze (Previous Runs) -> silver do baseline da Open-Meteo.

Um dia por linha: a máxima prevista pela Open-Meteo na véspera (previous_day1).
Só entram dias com as 24 horas preenchidas.
"""
from pyspark.sql import functions as F

from spark_utils import criar_spark

ORIGEM = "s3a://datalake/bronze/open_meteo/previous_runs/*/resposta.json"
OBSERVADO = "s3a://datalake/silver/open_meteo/observado"
DESTINO = "s3a://datalake/silver/open_meteo/baseline_previous_day1"


def main():
    spark = criar_spark("bronze_para_silver_baseline")

    bruto = spark.read.option("multiLine", True).json(ORIGEM)

    horas = (
        bruto.select(
            F.col("hourly.time").alias("hora"),
            F.col("hourly.temperature_2m_previous_day1").alias("temp"),
        )
        .select(F.explode(F.arrays_zip("hora", "temp")).alias("p"))
        .select(
            F.to_date(F.col("p.hora")).alias("data"),
            F.col("p.temp").cast("double").alias("temp"),
        )
    )

    diario = (
        horas.groupBy("data")
        .agg(
            F.max("temp").alias("temp_max_prevista_d1_c"),
            F.count("temp").alias("horas_preenchidas"),
        )
        .where(F.col("horas_preenchidas") == 24)
        .drop("horas_preenchidas")
        .withColumn("ano", F.year("data"))
    )

    diario.write.mode("overwrite").partitionBy("ano").parquet(DESTINO)

    # Conferências
    s = spark.read.parquet(DESTINO)
    r = s.agg(
        F.min("data").alias("inicio"),
        F.max("data").alias("fim"),
        F.count("*").alias("dias"),
        F.countDistinct("data").alias("dias_distintos"),
    ).first()
    print(f"baseline: {r['inicio']} a {r['fim']} | {r['dias']} dias | duplicados: {r['dias'] - r['dias_distintos']}")

    obs = spark.read.parquet(OBSERVADO).select("data", "temp_max_c")
    comp = s.join(obs, "data").withColumn(
        "erro_abs", F.abs(F.col("temp_max_prevista_d1_c") - F.col("temp_max_c"))
    )
    m = comp.agg(F.count("*").alias("n"), F.round(F.avg("erro_abs"), 3).alias("mae")).first()
    print(f"MAE da Open-Meteo (previsão de D-1) vs observado: {m['mae']} °C em {m['n']} dias")

    spark.stop()


if __name__ == "__main__":
    main()
