CREATE TABLE IF NOT EXISTS previsoes (
    data_alvo            DATE PRIMARY KEY,
    data_execucao        DATE NOT NULL,
    modelo               TEXT NOT NULL,
    temp_max_prevista_c  NUMERIC(5,2) NOT NULL,
    temp_max_openmeteo_c NUMERIC(5,2),
    temp_max_observada_c NUMERIC(5,2),
    criado_em            TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS metricas (
    data_execucao DATE NOT NULL,
    modelo        TEXT NOT NULL,
    mae           NUMERIC(6,3) NOT NULL,
    rmse          NUMERIC(6,3) NOT NULL,
    janela_dias   INT NOT NULL,
    campeao       BOOLEAN NOT NULL,
    PRIMARY KEY (data_execucao, modelo)
);
