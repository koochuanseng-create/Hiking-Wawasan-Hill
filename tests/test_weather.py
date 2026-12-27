import unittest
from datetime import datetime, time, timedelta
from unittest.mock import patch

from weather_wawasan_hill_puchong import TZ, generate_report


class GenerateReportTests(unittest.TestCase):
    def test_daily_rain_total_uses_zero_start_value(self):
        today = datetime.combine(datetime.now(TZ).date(), time.min, TZ)
        times = [int((today + timedelta(hours=hour)).timestamp()) for hour in range(48)]
        hourly = {
            "time": times,
            "temperature_2m": [25] * 48,
            "apparent_temperature": [27] * 48,
            "relative_humidity_2m": [80] * 48,
            "precipitation_probability": [20] * 48,
            "precipitation": [0.25] * 48,
            "weather_code": [1] * 48,
            "wind_speed_10m": [5] * 48,
            "uv_index": [3] * 48,
        }

        with patch("weather_wawasan_hill_puchong.fetch_forecast", return_value={"hourly": hourly}):
            report = generate_report()

        self.assertIn("DAY RAIN CHANCE (06:00–19:00): max 20% | total 3.5 mm", report)
        self.assertIn("TOP 5 HIKING WINDOWS (2.5 h)", report)


if __name__ == "__main__":
    unittest.main()
