import requests

URL = "https://previous-runs-api.open-meteo.com/v1/forecast"
params = {
    "latitude": -23.247931,
    "longitude": -45.888717,
    "hourly": "temperature_2m,temperature_2m_previous_day1",
    "start_date": "2024-01-01",
    "end_date": "2024-01-07",
    "timezone": "America/Sao_Paulo",
}
r = requests.get(URL, params=params, timeout=30)
r.raise_for_status()
h = r.json()["hourly"]

print("chaves:", list(h))
print("horas:", len(h["time"]))
for t, a, p in list(zip(h["time"], h["temperature_2m"], h["temperature_2m_previous_day1"]))[:6]:
    print(t, a, p)
