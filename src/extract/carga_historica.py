import json
from datetime import date, timedelta

from botocore.exceptions import ClientError

from extrair_open_meteo import (
    BUCKET,
    DAILY,
    LAT,
    LON,
    TZ,
    cliente_s3,
    sessao_http,
    validar_resposta,
)

ANOS = 5
ATRASO_DIAS = 6  # o archive tem atraso de 5 dias; 6 dá uma margem


def buscar_archive(inicio, fim):
    resposta = sessao_http().get(
        "https://archive-api.open-meteo.com/v1/archive",
        params={
            "latitude": LAT,
            "longitude": LON,
            "daily": DAILY,
            "timezone": TZ,
            "start_date": inicio.isoformat(),
            "end_date": fim.isoformat(),
        },
        timeout=60,
    )
    resposta.raise_for_status()
    dados = resposta.json()
    validar_resposta(dados)
    return dados


def chave_do_ano(ano):
    return f"bronze/open_meteo/archive/ano={ano}/resposta.json"


def ja_existe(s3, chave):
    try:
        s3.head_object(Bucket=BUCKET, Key=chave)
        return True
    except ClientError as erro:
        if erro.response["Error"]["Code"] in ("404", "NoSuchKey", "NotFound"):
            return False
        raise


def main():
    hoje = date.today()
    limite = hoje - timedelta(days=ATRASO_DIAS)
    s3 = cliente_s3()
    for ano in range(hoje.year - ANOS, hoje.year + 1):
        inicio = date(ano, 1, 1)
        fim = min(date(ano, 12, 31), limite)
        if fim < inicio:
            continue
        chave = chave_do_ano(ano)
        ano_completo = fim == date(ano, 12, 31)
        if ano_completo and ja_existe(s3, chave):
            print(f"{ano}: já existe, pulando")
            continue
        dados = buscar_archive(inicio, fim)
        s3.put_object(
            Bucket=BUCKET,
            Key=chave,
            Body=json.dumps(dados).encode("utf-8"),
            ContentType="application/json",
        )
        print(f"{ano}: {inicio} a {fim} gravado em {chave}")


if __name__ == "__main__":
    main()
