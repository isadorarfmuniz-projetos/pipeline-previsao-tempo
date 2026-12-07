from pyspark.sql import functions as F

VARIAVEIS = [
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "wind_speed_10m_max",
]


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
