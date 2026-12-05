import json
import os
from datetime import date

import boto3
import requests
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

load_dotenv()

LAT, LON = -23.247931, -45.888717
TZ = "America/Sao_Paulo"
DAILY = "temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max"
BUCKET = "datalake"


def sessao_http():
    sessao = requests.Session()
    retry = Retry(total=5, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504])
    sessao.mount("https://", HTTPAdapter(max_retries=retry))
    return sessao

def validar_resposta(dados):
    daily = dados.get("daily") if isinstance(dados, dict) else None
    if not daily or not daily.get("time"):
        raise ValueError("resposta da Open-Meteo sem dados diários")

def buscar_forecast():
    resposta = sessao_http().get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": LAT,
            "longitude": LON,
            "daily": DAILY,
            "timezone": TZ,
            "past_days": 7,
            "forecast_days": 2,
        },
        timeout=30,
    )
    resposta.raise_for_status()
    dados = resposta.json()
    validar_resposta(dados)
    return dados


def cliente_s3():
    return boto3.client(
        "s3",
        endpoint_url=os.getenv("MINIO_ENDPOINT", "http://localhost:9000"),
        aws_access_key_id=os.environ["MINIO_ROOT_USER"],
        aws_secret_access_key=os.environ["MINIO_ROOT_PASSWORD"],
        region_name="us-east-1",
    )


def gravar_bronze(dados, data_execucao):
    chave = f"bronze/open_meteo/forecast/data_execucao={data_execucao}/resposta.json"
    cliente_s3().put_object(
        Bucket=BUCKET,
        Key=chave,
        Body=json.dumps(dados).encode("utf-8"),
        ContentType="application/json",
    )
    return chave


if __name__ == "__main__":
    hoje = date.today().isoformat()
    print("gravado em:", gravar_bronze(buscar_forecast(), hoje))
