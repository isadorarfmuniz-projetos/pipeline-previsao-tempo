"""Gravação das previsões e métricas no Postgres (upsert idempotente)."""
import os
from datetime import date

import pandas as pd
import psycopg
from dotenv import load_dotenv

load_dotenv()

UPSERT_METRICAS = """
INSERT INTO metricas (data_execucao, modelo, mae, rmse, janela_dias, campeao)
VALUES (%s, %s, %s, %s, %s, %s)
ON CONFLICT (data_execucao, modelo) DO UPDATE
SET mae = EXCLUDED.mae, rmse = EXCLUDED.rmse,
    janela_dias = EXCLUDED.janela_dias, campeao = EXCLUDED.campeao
"""

UPSERT_PREVISAO = """
INSERT INTO previsoes (data_alvo, data_execucao, modelo, temp_max_prevista_c, temp_max_openmeteo_c)
VALUES (%s, %s, %s, %s, %s)
ON CONFLICT (data_alvo) DO UPDATE
SET data_execucao = EXCLUDED.data_execucao, modelo = EXCLUDED.modelo,
    temp_max_prevista_c = EXCLUDED.temp_max_prevista_c,
    temp_max_openmeteo_c = EXCLUDED.temp_max_openmeteo_c,
    criado_em = now()
"""


def conectar():
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        dbname=os.getenv("POSTGRES_DB", "clima"),
        user=os.getenv("POSTGRES_USER", "postgres"),
        password=os.environ["POSTGRES_PASSWORD"],
    )


def gravar_ciclo(execucao, tabela, campeao, janela, data_alvo, previsao, om_prev, df):
    """Grava métricas e previsão de hoje e preenche o observado das previsões antigas."""
    execucao = date.fromisoformat(execucao)
    with conectar() as con:
        for _, r in tabela.iterrows():
            con.execute(UPSERT_METRICAS, (
                execucao, r["modelo"], float(r["MAE"]), float(r["RMSE"]),
                janela, bool(r["modelo"] == campeao),
            ))
        con.execute(UPSERT_PREVISAO, (
            data_alvo, execucao, campeao, round(float(previsao), 2), round(float(om_prev), 2),
        ))

        observados = {
            pd.Timestamp(d).date(): float(t)
            for d, t in zip(df["data"], df["temp_max_c"]) if pd.notna(t)
        }
        pendentes = [
            r[0] for r in con.execute(
                "SELECT data_alvo FROM previsoes WHERE temp_max_observada_c IS NULL"
            ).fetchall()
        ]
        preenchidos = 0
        for d in pendentes:
            if d in observados:
                con.execute(
                    "UPDATE previsoes SET temp_max_observada_c = %s WHERE data_alvo = %s",
                    (observados[d], d),
                )
                preenchidos += 1
    print(f"Postgres: previsão de {data_alvo} gravada; {preenchidos} observado(s) preenchido(s).")
