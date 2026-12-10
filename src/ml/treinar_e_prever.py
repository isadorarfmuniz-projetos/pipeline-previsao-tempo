"""Uma execução do ciclo de ML:
1. treina os desafiantes com tudo que é anterior à janela de avaliação;
2. avalia todos (e as referências) nos últimos 60 dias, no mesmo conjunto de dias;
3. escolhe o campeão pelo menor MAE e registra tudo no MLflow;
4. regrava o campeão com todos os dados e gera a previsão para o próximo dia.
"""
import os
from datetime import date

import mlflow
import mlflow.sklearn
import pandas as pd
from mlflow import MlflowClient

from avaliar_baselines import ALVO, NAO_FEATURES, metricas
from avaliar_correcao import gb, ridge
from dados import carregar_dataset, previsao_openmeteo
from banco import gravar_ciclo

EXPERIMENTO = "previsao-temp-max-sjc"
JANELA_DIAS = 60
MARGEM = 0.03  # o desafiante precisa ganhar da Open-Meteo por pelo menos 3% de MAE
TIPOS_CONFIAVEIS = ["sklearn.ensemble._hist_gradient_boosting.predictor.TreePredictor"]

# nome: (construtor, conjunto de features, aprende o resíduo da Open-Meteo?)
CANDIDATOS = {
    "ridge_historico": (ridge, "base", False),
    "ridge_residuo": (ridge, "com_om", True),
    "boosting_residuo": (gb, "com_om", True),
}


def prever(modelo, X, om, residuo):
    p = modelo.predict(X)
    return om.to_numpy() + p if residuo else p


def main():
    mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000"))
    mlflow.set_experiment(EXPERIMENTO)
    execucao = date.today().isoformat()

    df = carregar_dataset()
    df["data_alvo"] = pd.to_datetime(df["data_alvo"])
    base = [
        c for c in df.columns
        if c not in NAO_FEATURES and pd.api.types.is_numeric_dtype(df[c])
    ]
    cols = {"base": base, "com_om": base + ["baseline_openmeteo"]}

    rotulado = df.dropna(subset=[ALVO, "baseline_openmeteo"] + base)
    fim = rotulado["data_alvo"].max()
    inicio = fim - pd.Timedelta(days=JANELA_DIAS - 1)
    treino = rotulado[rotulado["data_alvo"] < inicio]
    aval = rotulado[rotulado["data_alvo"] >= inicio]
    y = aval[ALVO]
    om = aval["baseline_openmeteo"]
    print(f"treino: {len(treino)} dias | avaliação: {len(aval)} dias "
          f"({inicio.date()} a {fim.date()})")

    resultados = {}  # nome -> (métricas, run_id)

    def registrar(nome, pred, modelo=None, n_treino=0, n_features=0):
        m = metricas(nome, y, pred)
        with mlflow.start_run(run_name=nome) as run:
            mlflow.set_tag("data_execucao", execucao)
            mlflow.log_params({
                "modelo": nome,
                "janela_avaliacao_dias": JANELA_DIAS,
                "avaliacao_inicio": str(inicio.date()),
                "avaliacao_fim": str(fim.date()),
                "dias_treino": n_treino,
                "n_features": n_features,
            })
            mlflow.log_metrics({"mae": m["MAE"], "rmse": m["RMSE"]})
            if modelo is not None:
                mlflow.sklearn.log_model(modelo, name="modelo", skops_trusted_types=TIPOS_CONFIAVEIS)
        resultados[nome] = (m, run.info.run_id)

    # Referências (não treinam)
    registrar("open_meteo", om)
    registrar("persistencia", aval["temp_max_c"])

    # Desafiantes
    for nome, (construtor, grupo, residuo) in CANDIDATOS.items():
        alvo_treino = treino[ALVO] - treino["baseline_openmeteo"] if residuo else treino[ALVO]
        modelo = construtor().fit(treino[cols[grupo]], alvo_treino)
        pred = prever(modelo, aval[cols[grupo]], om, residuo)
        registrar(nome, pred, modelo, len(treino), len(cols[grupo]))

    tabela = pd.DataFrame([m for m, _ in resultados.values()]).sort_values("MAE")
    print()
    print(tabela.to_string(index=False))

    mae = tabela.set_index("modelo")["MAE"]
    melhor = mae.drop(["open_meteo", "persistencia"]).idxmin()
    campeao = melhor if mae[melhor] <= mae["open_meteo"] * (1 - MARGEM) else "open_meteo"
    MlflowClient().set_tag(resultados[campeao][1], "campeao", "true")

    # Previsão para o próximo dia, com o campeão
    ultimo = df[df[ALVO].isna()].dropna(subset=base).iloc[-1]
    data_alvo = ultimo["data_alvo"].date()
    om_prev = previsao_openmeteo(data_alvo)
    if om_prev is None:
        raise SystemExit(f"Sem previsão da Open-Meteo para {data_alvo} na silver previsao.")

    if campeao == "open_meteo":
        previsao = om_prev
    elif campeao == "persistencia":
        previsao = float(ultimo["temp_max_c"])
    else:
        construtor, grupo, residuo = CANDIDATOS[campeao]
        alvo_total = rotulado[ALVO] - rotulado["baseline_openmeteo"] if residuo else rotulado[ALVO]
        modelo = construtor().fit(rotulado[cols[grupo]], alvo_total)
        linha = ultimo.to_frame().T.copy()
        linha["baseline_openmeteo"] = om_prev
        X = linha[cols[grupo]].astype(float)
        p = float(modelo.predict(X)[0])
        previsao = om_prev + p if residuo else p

    gravar_ciclo(execucao, tabela, campeao, JANELA_DIAS, data_alvo, previsao, om_prev, df)
    print(f"\ncampeão: {campeao}")
    print(f"previsão da máxima para {data_alvo}: {previsao:.1f} °C (Open-Meteo: {om_prev:.1f} °C)")


if __name__ == "__main__":
    main()
