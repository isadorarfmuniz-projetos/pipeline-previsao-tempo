import requests
import pandas as pd
from datetime import date, timedelta

LAT, LON = -23.247931, -45.888717
TZ = "America/Sao_Paulo"
DAILY = "temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max"

def get(url, **params):
    params.update(latitude=LAT, longitude=LON, daily=DAILY, timezone=TZ)
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    return r.json()


# previsão: últimos 3 dias, hoje e amanhã
fc = get("https://api.open-meteo.com/v1/forecast", past_days=3, forecast_days=2)
print(fc["daily_units"])
print(pd.DataFrame(fc["daily"]))

# histórico: um mês antigo
ar = get(
    "https://archive-api.open-meteo.com/v1/archive",
    start_date="2024-03-01",
    end_date="2024-03-31",
)
df = pd.DataFrame(ar["daily"])
print(df.head())
print(df.describe())

fim = date.today() - timedelta(days=6)
ini = fim - timedelta(days=9)

ar2 = get(
    "https://archive-api.open-meteo.com/v1/archive",
    start_date=ini.isoformat(),
    end_date=fim.isoformat(),
)
fc2 = get("https://api.open-meteo.com/v1/forecast", past_days=30, forecast_days=1)

a = pd.DataFrame(ar2["daily"]).set_index("time")[["temperature_2m_max"]]
f = pd.DataFrame(fc2["daily"]).set_index("time")[["temperature_2m_max"]]
comp = a.join(f, lsuffix="_archive", rsuffix="_forecast", how="inner")
comp["diferenca"] = comp["temperature_2m_max_forecast"] - comp["temperature_2m_max_archive"]
print(comp)