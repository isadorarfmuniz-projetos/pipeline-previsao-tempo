"""Carga do baseline da Open-Meteo (Previous Runs API) na bronze.

Um arquivo por ano: bronze/open_meteo/previous_runs/ano=AAAA/resposta.json
Anos passados já gravados são pulados; o ano corrente é sempre regravado.
"""
import json
from datetime import date, timedelta

import requests
from botocore.exceptions import ClientError
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from extrair_open_meteo import cliente_s3

URL = "https://previous-runs-api.open-meteo.com/v1/forecast"
BUCKET = "datalake"
LATITUDE = -23.247931
LONGITUDE = -45.888717
PRIMEIRO_ANO = 2024


def sessao():
    s = requests.Session()
    retry = Retry(total=5, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504])
    s.mount("https://", HTTPAdapter(max_retries=retry))
    return s


def chave(ano):
    return f"bronze/open_meteo/previous_runs/ano={ano}/resposta.json"


def existe(s3, key):
    try:
        s3.head_object(Bucket=BUCKET, Key=key)
        return True
    except ClientError:
        return False


def buscar(s, ini, fim):
    r = s.get(URL, params={
        "latitude": LATITUDE,
        "longitude": LONGITUDE,
        "hourly": "temperature_2m_previous_day1",
        "start_date": ini.isoformat(),
        "end_date": fim.isoformat(),
        "timezone": "America/Sao_Paulo",
    }, timeout=60)
    r.raise_for_status()
    dados = r.json()
    if not dados.get("hourly", {}).get("time"):
        raise ValueError(f"Resposta sem horas para {ini} a {fim}")
    return dados


def main():
    hoje = date.today()
    ontem = hoje - timedelta(days=1)
    s, s3 = sessao(), cliente_s3()

    for ano in range(PRIMEIRO_ANO, hoje.year + 1):
        key = chave(ano)
        if ano < hoje.year and existe(s3, key):
            print(f"{ano}: já existe, pulando")
            continue
        ini = date(ano, 1, 1)
        fim = min(date(ano, 12, 31), ontem)
        dados = buscar(s, ini, fim)
        s3.put_object(
            Bucket=BUCKET, Key=key,
            Body=json.dumps(dados).encode("utf-8"),
            ContentType="application/json",
        )
        print(f"{ano}: gravado {key} ({len(dados['hourly']['time'])} horas)")


if __name__ == "__main__":
    main()
