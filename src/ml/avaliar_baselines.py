"""Compara persistência, regressão linear, gradient boosting e Open-Meteo.

Divisão por tempo: treino com alvos até 2025-12-31, teste com alvos em 2026
(somente dias em que a previsão da Open-Meteo existe).
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression

from dados import carregar_dataset

ALVO = "alvo_temp_max_c"
CORTE = pd.Timestamp("2025-12-31")
NAO_FEATURES = {"data", "data_alvo", ALVO, "ano", "cidade", "baseline_openmeteo"}


def metricas(nome, y, pred):
    erro = np.asarray(pred) - np.asarray(y)
    return {
        "modelo": nome,
        "MAE": round(float(np.abs(erro).mean()), 3),
        "RMSE": round(float(np.sqrt((erro**2).mean())), 3),
    }


def main():
    df = carregar_dataset() # pega a gold e transforma em dataframe pandas
    df["data_alvo"] = pd.to_datetime(df["data_alvo"])
    print("colunas:", list(df.columns))

    features = [
        c for c in df.columns
        if c not in NAO_FEATURES and pd.api.types.is_numeric_dtype(df[c])
    ]
    print(f"{len(features)} features:", features)
    if "temp_max_c" not in df.columns:
        raise SystemExit("Coluna temp_max_c (persistência) não está na gold; veja a lista de colunas acima.")

    modelagem = df.dropna(subset=[ALVO] + features)
    treino = modelagem[modelagem["data_alvo"] <= CORTE]
    teste = modelagem[
        (modelagem["data_alvo"] > CORTE) & modelagem["baseline_openmeteo"].notna()
    ]
    print(f"treino: {len(treino)} dias | teste: {len(teste)} dias "
          f"({teste['data_alvo'].min().date()} a {teste['data_alvo'].max().date()})")

    y = teste[ALVO]
    resultados = [
        metricas("persistência (hoje = amanhã)", y, teste["temp_max_c"]),
        metricas("Open-Meteo (previsão de D-1)", y, teste["baseline_openmeteo"]),
    ]

    lin = LinearRegression().fit(treino[features], treino[ALVO])
    resultados.append(metricas("regressão linear", y, lin.predict(teste[features])))

    gb = HistGradientBoostingRegressor(random_state=42).fit(treino[features], treino[ALVO])
    resultados.append(metricas("gradient boosting", y, gb.predict(teste[features])))

    print()
    print(pd.DataFrame(resultados).sort_values("MAE").to_string(index=False))


if __name__ == "__main__":
    main()
