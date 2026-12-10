"""Modelos que usam a previsão da Open-Meteo como feature / base de correção.

Treino: alvos de 2024-01-20 a 2025-12-31 (onde o baseline existe).
Teste: alvos de 2026. Todos os modelos veem exatamente os mesmos dias.
"""
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from avaliar_baselines import ALVO, CORTE, NAO_FEATURES, metricas
from dados import carregar_dataset


def ridge():
    return make_pipeline(StandardScaler(), Ridge(alpha=10.0))


def gb():
    return HistGradientBoostingRegressor(
        max_depth=3, learning_rate=0.05, max_iter=200, random_state=42
    )


def main():
    df = carregar_dataset()
    df["data_alvo"] = pd.to_datetime(df["data_alvo"])
    base = [
        c for c in df.columns
        if c not in NAO_FEATURES and pd.api.types.is_numeric_dtype(df[c])
    ]
    com_om = base + ["baseline_openmeteo"]

    d = df.dropna(subset=[ALVO, "baseline_openmeteo"] + base)
    treino = d[d["data_alvo"] <= CORTE]
    teste = d[d["data_alvo"] > CORTE]
    print(f"treino: {len(treino)} dias | teste: {len(teste)} dias")

    y = teste[ALVO]
    om_teste = teste["baseline_openmeteo"]
    resid_treino = treino[ALVO] - treino["baseline_openmeteo"]
    res = [metricas("Open-Meteo (referência)", y, om_teste)]

    res.append(metricas(
        "Open-Meteo + viés médio do treino", y, om_teste + resid_treino.mean()
    ))

    m = ridge().fit(treino[base], treino[ALVO])
    res.append(metricas("ridge só com histórico (mesma janela)", y, m.predict(teste[base])))

    m = ridge().fit(treino[com_om], treino[ALVO])
    res.append(metricas("ridge histórico + Open-Meteo", y, m.predict(teste[com_om])))

    m = ridge().fit(treino[com_om], resid_treino)
    res.append(metricas("Open-Meteo + correção (ridge no resíduo)", y, om_teste + m.predict(teste[com_om])))

    m = gb().fit(treino[com_om], resid_treino)
    res.append(metricas("Open-Meteo + correção (boosting no resíduo)", y, om_teste + m.predict(teste[com_om])))

    print()
    print(pd.DataFrame(res).sort_values("MAE").to_string(index=False))


if __name__ == "__main__":
    main()
