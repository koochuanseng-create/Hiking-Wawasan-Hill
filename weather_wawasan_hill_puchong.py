#!/usr/bin/env python3
"""
Wawasan Hill (Bukit Wawasan), Puchong, Selangor — Hiking Weather Advisor
Android-compatible version (no pandas / no zoneinfo dependency).
"""

import json
import ssl
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
from urllib.request import urlopen

import certifi

# ----------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------
LAT, LON = 2.9750, 101.6150        # Wawasan Hill, Puchong, Selangor
TZ = timezone(timedelta(hours=8))  # Asia/Kuala_Lumpur is permanently UTC+8
HIKE_DURATION_H = 2.5              # total time to complete the hike
HILL_HEIGHT_M = 233                # summit elevation
MIN_START_H, MAX_START_H = 6, 16   # candidate start hours
STEP_MIN = 30                      # evaluate starts every 30 minutes

WMO = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Rime fog",
    51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
    61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
    95: "Thunderstorm", 96: "Thunderstorm + slight hail", 99: "Thunderstorm + heavy hail",
}


# ----------------------------------------------------------------------
# 1. Fetch forecast
# ----------------------------------------------------------------------
def fetch_forecast():
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": LAT,
        "longitude": LON,
        "hourly": [
            "temperature_2m", "apparent_temperature", "relative_humidity_2m",
            "precipitation_probability", "precipitation",
            "weather_code", "wind_speed_10m", "uv_index",
        ],
        "daily": ["sunrise", "sunset"],
        "timezone": "Asia/Kuala_Lumpur",
        "timeformat": "unixtime",
        "forecast_days": 2,
    }
    request_url = f"{url}?{urlencode(params, doseq=True)}"
    ssl_context = ssl.create_default_context(cafile=certifi.where())
    with urlopen(request_url, timeout=20, context=ssl_context) as response:
        return json.loads(response.read().decode("utf-8"))


def build_hourly_list(data):
    h = data["hourly"]
    rows = []
    for i in range(len(h["time"])):
        code = h["weather_code"][i]
        rows.append({
            "time": datetime.fromtimestamp(h["time"][i], TZ),
            "temp_c": float(h["temperature_2m"][i]),
            "feels_c": float(h["apparent_temperature"][i]),
            "humidity": float(h["relative_humidity_2m"][i]),
            "rain_prob": float(h["precipitation_probability"][i]),
            "rain_mm": float(h["precipitation"][i]),
            "code": code,
            "wind_kmh": float(h["wind_speed_10m"][i]),
            "uv": float(h["uv_index"][i]),
            "desc": WMO.get(code, "Unknown"),
        })
    return rows


# ----------------------------------------------------------------------
# 2. Score a 2.5-hour hiking window (lower penalty = better)
# ----------------------------------------------------------------------
def score_window(win, start_hour: int):
    max_prob = max(r["rain_prob"] for r in win)
    total_mm = sum(r["rain_mm"] for r in win)
    max_uv   = max(r["uv"] for r in win)
    max_feel = max(r["feels_c"] for r in win)
    max_wind = max(r["wind_kmh"] for r in win)

    penalty = 0.0
    penalty += max_prob * 0.55
    penalty += total_mm * 12.0
    penalty += max(0.0, max_uv - 5) * 4.0
    penalty += max(0.0, max_feel - 31) * 2.5
    penalty += max(0.0, max_wind - 20) * 1.0
    penalty += 10 if start_hour >= 13 else (5 if start_hour >= 12 else 0)
    penalty += 8 if max_prob >= 60 else 0

    suitability = max(0.0, 100.0 - penalty)
    return suitability, {
        "rain_prob": max_prob, "rain_mm": total_mm, "uv": max_uv,
        "feels": max_feel, "wind": max_wind,
    }


def rating(s):
    if s >= 75: return "EXCELLENT"
    if s >= 55: return "GOOD"
    if s >= 35: return "MARGINAL"
    return "AVOID"


# ----------------------------------------------------------------------
# 3. Analysis + recommendation (returns text)
# ----------------------------------------------------------------------
def generate_report():
    lines = []
    add = lines.append

    add("=" * 58)
    add(f"WAWASAN HILL WEATHER ADVISOR")
    add(f"Puchong, Selangor ({LAT:.4f}, {LON:.4f})")
    add(f"Summit: {HILL_HEIGHT_M} m | Hike: {HIKE_DURATION_H} h")
    add("Lapse rate: ~1.7 °C cooler at the top")
    add("=" * 58)

    try:
        data = fetch_forecast()
    except Exception as e:
        add(f"\nCould not reach Open-Meteo:\n{e}")
        return "\n".join(lines)

    rows = build_hourly_list(data)
    now = datetime.now(TZ)

    today = now.date()
    target_day = today + timedelta(days=1) if now.hour >= MAX_START_H else today

    day_rows = [r for r in rows if r["time"].date() == target_day]
    add(f"\nForecast day: {target_day}  (local {now:%H:%M} UTC+8)")

    # ---- Hourly table (06:00–19:00) -----------------------------------
    add("\nHOURLY FORECAST (06:00–19:00)")
    add("-" * 58)
    add(f"{'Time':<6}{'Temp':>6}{'Feels':>7}{'Hum':>6}{'Rain%':>7}{'mm':>6}{'UV':>5}{'Wind':>6}  Cond")

    view = [r for r in day_rows if 6 <= r["time"].hour <= 19]
    for r in view:
        add(f"{r['time']:%H:%M} {r['temp_c']:>5.1f}° {r['feels_c']:>6.1f}° "
            f"{r['humidity']:>5.0f}% {r['rain_prob']:>6.0f}% {r['rain_mm']:>5.1f} "
            f"{r['uv']:>4.1f} {r['wind_kmh']:>4.0f}k  {r['desc']}")

    # ---- Daily rain summary ------------------------------------------
    day_prob = max((r["rain_prob"] for r in view), default=0.0)
    day_mm = sum((r["rain_mm"] for r in view), default=0.0)
    add("-" * 58)
    add(f"DAY RAIN CHANCE (06:00–19:00): max {day_prob:.0f}% | total {day_mm:.1f} mm")
    if day_prob < 30:
        add("-> Low rain risk. Trail firm; carry a light poncho anyway.")
    elif day_prob < 60:
        add("-> Moderate risk. Bring rain gear; red-earth sections slippery.")
    else:
        add("-> High rain risk. Consider postponing; trails muddy & slick.")

    # ---- Candidate 2.5-h windows -------------------------------------
    results = []
    if day_rows:
        base = day_rows[0]["time"].replace(hour=MIN_START_H, minute=0, second=0, microsecond=0)
        end_limit = day_rows[0]["time"].replace(hour=MAX_START_H, minute=30, second=0, microsecond=0)
        start = base
        while start <= end_limit:
            s = start
            e = s + timedelta(hours=HIKE_DURATION_H)
            win = [
                r for r in day_rows
                if s <= r["time"] <= s + timedelta(hours=2)
            ]
            if win:
                suit, det = score_window(win, s.hour)
                results.append((s, e, suit, det))
            start += timedelta(minutes=STEP_MIN)

    results.sort(key=lambda x: x[2], reverse=True)

    if not results:
        add("\nNo candidate windows available for this forecast day.")
        return "\n".join(lines)

    add("\nTOP 5 HIKING WINDOWS (2.5 h)")
    add("-" * 58)
    add(f"{'#':<3}{'Start':<7}{'Finish':<8}{'Score':>6}{'Rain%':>7}{'mm':>6}{'UV':>5}{'Feels':>7}  Rating")
    for i, (s, e, suit, det) in enumerate(results[:5], 1):
        add(f"#{i:<2}{s:%H:%M}  {e:%H:%M}  {suit:>6.0f} {det['rain_prob']:>6.0f}% "
            f"{det['rain_mm']:>5.1f} {det['uv']:>4.1f} {det['feels']:>6.1f}°  {rating(suit)}")

    # ---- Final recommendation ----------------------------------------
    best_s, best_e, best_score, best_det = results[0]
    add("\n" + "=" * 58)
    add("RECOMMENDATION")
    add("=" * 58)
    add(f"Best slot : {best_s:%a %d %b %Y, %H:%M} -> {best_e:%H:%M}")
    add(f"Duration  : {HIKE_DURATION_H} h | Score: {best_score:.0f}/100 ({rating(best_score)})")
    add(f"Rain chance: {best_det['rain_prob']:.0f}% (~{best_det['rain_mm']:.1f} mm)")
    add(f"Peak feels: {best_det['feels']:.1f}°C | UV: {best_det['uv']:.1f} | Wind: {best_det['wind']:.0f} km/h")

    if best_score < 40:
        add("\nAVOID: No safe low-risk window. Recommend postponing.")
    else:
        add("\nPrep tips for Wawasan Hill:")
        add("- 1.5–2 L water per person; ~1.7°C cooler at the top.")
        add("- Slippery red earth after rain — wear grip shoes.")
        add("- Start early; Selangor storms peak 14:00–17:00.")
        add("- Bring a light poncho even on good days.")
        add("- Confirm park gate opening hours (~06:30–07:00).")
    add("=" * 58)

    return "\n".join(lines)


if __name__ == "__main__":
    print(generate_report())
