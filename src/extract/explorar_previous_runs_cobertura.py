import requests

URL = "https://previous-runs-api.open-meteo.com/v1/forecast"
INICIOS = [
    "2024-01-01", "2024-04-01", "2024-07-01", "2024-10-01",
    "2025-01-01", "2025-04-01", "2025-07-01", "2025-10-01",
    "2026-01-01", "2026-04-01", "2026-07-01", "2026-10-01",
]

for ini in INICIOS:
    ano, mes, _ = map(int, ini.split("-"))
    fim = f"{ano}-{mes:02d}-07"
    r = requests.get(URL, params={
        "latitude": -23.247931,
        "longitude": -45.888717,
        "hourly": "temperature_2m_previous_day1",
        "start_date": ini,
        "end_date": fim,
        "timezone": "America/Sao_Paulo",
    }, timeout=30)
    if r.status_code != 200:
        print(ini, "-> erro", r.status_code, r.text[:80])
        continue
    v = r.json()["hourly"]["temperature_2m_previous_day1"]
    ok = sum(x is not None for x in v)
    print(ini, f"-> {ok}/{len(v)} horas preenchidas")
