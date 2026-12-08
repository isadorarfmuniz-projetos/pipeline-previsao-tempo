# Dicionário de dados

## Localização

| Campo | Valor |
| --- | --- |
| Cidade | São José dos Campos (SP) |
| Latitude | -23.247931 |
| Longitude | -45.888717 |
| Fuso horário | America/Sao_Paulo |

## Fonte

Open-Meteo, API gratuita e sem chave, para uso não comercial. Os dados usam a licença CC BY 4.0, então o dashboard e o README devem citar a Open-Meteo.

| Endpoint | Uso no projeto |
| --- | --- |
| `https://archive-api.open-meteo.com/v1/archive` | Carga histórica de dias com mais de 5 dias |
| `https://api.open-meteo.com/v1/forecast` | Últimos dias (`past_days`), hoje e a previsão de amanhã |

## Variáveis diárias

| Variável | Descrição | Unidade |
| --- | --- | --- |
| `temperature_2m_max` | Temperatura máxima do dia | °C |
| `temperature_2m_min` | Temperatura mínima do dia | °C |
| `precipitation_sum` | Chuva total do dia | mm |
| `wind_speed_10m_max` | Velocidade máxima do vento a 10 m | km/h |

As unidades acima devem ser conferidas com o campo `daily_units` da resposta da API.

## Alvo do modelo

Temperatura máxima do dia seguinte (`temperature_2m_max` de D+1), prevista na execução do dia D.

## Regras de fontes

- O `archive` tem atraso de 5 dias, então só serve para dias mais antigos.
- O "observado" dos últimos dias vem do `forecast` com `past_days` (de 0 a 92).
- A previsão de referência (baseline) é a própria previsão da Open-Meteo para amanhã, gravada todo dia.
- O parâmetro `timezone` é obrigatório quando se pedem variáveis diárias.
- O "observado" é um valor de modelo (reanálise), não de estação meteorológica.

## Limites

Uso não comercial: menos de 10.000 chamadas por dia, 5.000 por hora e 600 por minuto.

## Gold: features diárias

Tabela `gold/open_meteo/features_diarias`, uma linha por dia. As features de um dia D usam apenas dados até D. O alvo é a temperatura máxima de D+1; a linha mais recente fica sem alvo e é usada para prever o dia seguinte.

| Coluna | Descrição |
| --- | --- |
| `temp_max_lag1`, `temp_max_lag2`, `temp_max_lag7` | Temperatura máxima de 1, 2 e 7 dias antes |
| `temp_max_media3`, `temp_max_media7`, `temp_max_media14` | Média móvel da máxima, incluindo o dia D |
| `chuva_soma7`, `vento_media7` | Chuva acumulada e vento médio dos últimos 7 dias |
| `sen_dia`, `cos_dia` | Dia do ano em seno e cosseno |
| `alvo_temp_max_c` | Máxima do dia seguinte (alvo do modelo) |

## Silver: baseline da Open-Meteo (previous_day1)

Caminho: `silver/open_meteo/baseline_previous_day1` (partição `ano`).

| coluna | descrição |
|---|---|
| data | dia previsto (data alvo) |
| temp_max_prevista_d1_c | máxima do dia segundo a previsão feita na véspera (máximo das 24 horas de `temperature_2m_previous_day1`) |

- Cobertura: 20/01/2024 em diante (antes disso a API não devolve a previsão de D-1 para a região).
- Só entram dias com as 24 horas preenchidas.
- MAE contra o observado (até 07/12/2026): 0,921 °C em 1052 dias.
- Período de avaliação dos modelos: o mesmo do baseline, para a comparação ser justa.
