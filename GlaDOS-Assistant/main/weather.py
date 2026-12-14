# -*- coding: utf-8 -*-
"""
Weather module.
- Current conditions: tomorrow.io
- Severe weather alerts: api.weather.gov (NWS, no key required)
Lat/lon are hardcoded below - no geocoding lookup.
"""

import config
import requests

TOMORROW_URL = "https://api.tomorrow.io/v4/weather/realtime"
NWS_ALERTS_URL = "https://api.weather.gov/alerts/active"

TOMORROW_API_KEY = config.get("TOMORROW_API_KEY")

# Set your coordinates in .env
LAT = float(config.get("LAT", "0"))
LON = float(config.get("LON", "0"))

# NWS requires a descriptive User-Agent identifying the app/contact
NWS_HEADERS = {"User-Agent": f"GLaDOS-weather-module (contact: {config.get('CONTACT_EMAIL', 'not-set')})"}
 
# tomorrow.io weatherCode -> plain text
# https://docs.tomorrow.io/reference/data-layers-weather-codes
TOMORROW_CODES = {
    1000: "clear sky",
    1100: "mostly clear",
    1101: "partly cloudy",
    1102: "mostly cloudy",
    1001: "overcast",
    2000: "fog",
    2100: "light fog",
    4000: "drizzle",
    4001: "rain",
    4200: "light rain",
    4201: "heavy rain",
    5000: "snow",
    5001: "flurries",
    5100: "light snow",
    5101: "heavy snow",
    6000: "freezing drizzle",
    6001: "freezing rain",
    6200: "light freezing rain",
    6201: "heavy freezing rain",
    7000: "ice pellets",
    7101: "heavy ice pellets",
    7102: "light ice pellets",
    8000: "thunderstorm",
}
 
 
def get_weather_alerts():
    """Returns a list of active NWS alerts for the area, most severe first.
    Empty list if nothing active. Each item: {event, severity, headline, description, instruction}."""
    r = requests.get(
        NWS_ALERTS_URL,
        params={"point": f"{LAT},{LON}"},
        headers=NWS_HEADERS,
        timeout=10,
    )
    r.raise_for_status()
    features = r.json().get("features", [])
 
    severity_order = {"Extreme": 0, "Severe": 1, "Moderate": 2, "Minor": 3, "Unknown": 4}
 
    alerts = []
    for f in features:
        props = f.get("properties", {})
        alerts.append({
            "event": props.get("event", "Weather Alert"),
            "severity": props.get("severity", "Unknown"),
            "headline": props.get("headline", ""),
            "description": props.get("description", ""),
            "instruction": props.get("instruction", ""),
        })
 
    alerts.sort(key=lambda a: severity_order.get(a["severity"], 4))
 
    # Only Severe/Extreme should override the normal report - Minor/Moderate/Unknown are dropped
    alerts = [a for a in alerts if a["severity"] in ("Extreme", "Severe")]
 
    return alerts
 
 
def get_weather():
    r = requests.get(
        TOMORROW_URL,
        params={
            "location": f"{LAT},{LON}",
            "units": "imperial",
            "apikey": TOMORROW_API_KEY,
        },
        timeout=10,
    )
    r.raise_for_status()
    return r.json()["data"]["values"]
 
 
def get_weather_summary():
    """Returns a dict of current conditions, same shape as the old Open-Meteo
    version so main.py doesn't need to change field names."""
    values = get_weather()
    code = values.get("weatherCode")
    return {
        "weather_description": TOMORROW_CODES.get(code, f"unknown conditions (code {code})"),
        "temperature_2m": values.get("temperature"),
        "relative_humidity_2m": values.get("humidity"),
        "precipitation": values.get("precipitationIntensity"),
        "wind_speed_10m": values.get("windSpeed"),
    }
 