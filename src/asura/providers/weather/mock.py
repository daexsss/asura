"""Mock Weather Provider for testing without API keys"""
from datetime import datetime, timezone, timedelta
from typing import Optional
import random

from asura.domain.models import WeatherData, Location
from asura.domain.enums import (
    WeatherPhenomenon,
    PrecipitationIntensity,
    DataSource,
)
from .base import WeatherProvider


class MockWeatherProvider(WeatherProvider):
    """模拟天气Provider - 用于无API Key时的开发和测试"""

    def __init__(self, scenario: str = "default"):
        """
        Args:
            scenario: 测试场景 - default, rainy, foggy, polluted, clear
        """
        self.scenario = scenario
        self._scenario_data = self._get_scenario_data()

    @property
    def name(self) -> str:
        return "MockWeather"

    async def get_current_weather(self, location: Location) -> Optional[WeatherData]:
        """获取模拟天气数据"""
        fetch_time = datetime.now(timezone.utc)

        # Base data from scenario
        base = self._scenario_data.copy()

        # Add some randomness
        if base["temperature"] is not None:
            base["temperature"] += random.uniform(-2, 2)

        valid_until = fetch_time + timedelta(minutes=10)

        return WeatherData(
            temperature=base["temperature"],
            apparent_temperature=base.get("apparent_temperature"),
            weather=base["weather"],
            precipitation_intensity=base["precipitation_intensity"],
            precipitation_type=base["precipitation_type"],
            visibility=base["visibility"],
            humidity=base.get("humidity"),
            wind_speed=base.get("wind_speed"),
            wind_direction=base.get("wind_direction"),
            pressure=base.get("pressure"),
            aqi=base.get("aqi"),
            pm25=base.get("pm25"),
            pm10=base.get("pm10"),
            source=DataSource.MOCK_WEATHER,
            data_time=fetch_time,
            fetch_time=fetch_time,
            valid_until=valid_until,
            location=location,
        )

    async def get_daily_forecast(self, location: Location) -> Optional[dict]:
        """Mock daily forecast"""
        return {
            "daily": {
                "status": "ok"
            }
        }

    def _get_scenario_data(self) -> dict:
        """获取场景数据"""
        scenarios = {
            "default": {
                "temperature": 18.0,
                "apparent_temperature": 17.0,
                "weather": WeatherPhenomenon.PARTLY_CLOUDY,
                "precipitation_intensity": 0.0,
                "precipitation_type": PrecipitationIntensity.NONE,
                "visibility": 15000.0,
                "humidity": 65.0,
                "wind_speed": 3.5,
                "wind_direction": 180.0,
                "pressure": 1013.0,
                "aqi": 55,
                "pm25": 25.0,
                "pm10": 45.0,
            },
            "rainy": {
                "temperature": 12.0,
                "apparent_temperature": 10.0,
                "weather": WeatherPhenomenon.MODERATE_RAIN,
                "precipitation_intensity": 5.5,
                "precipitation_type": PrecipitationIntensity.MODERATE,
                "visibility": 800.0,
                "humidity": 90.0,
                "wind_speed": 8.0,
                "wind_direction": 220.0,
                "pressure": 1005.0,
                "aqi": 45,
                "pm25": 20.0,
                "pm10": 35.0,
            },
            "foggy": {
                "temperature": 8.0,
                "apparent_temperature": 6.0,
                "weather": WeatherPhenomenon.FOG,
                "precipitation_intensity": 0.0,
                "precipitation_type": PrecipitationIntensity.NONE,
                "visibility": 200.0,
                "humidity": 95.0,
                "wind_speed": 1.0,
                "wind_direction": 90.0,
                "pressure": 1015.0,
                "aqi": 80,
                "pm25": 45.0,
                "pm10": 65.0,
            },
            "polluted": {
                "temperature": 22.0,
                "apparent_temperature": 23.0,
                "weather": WeatherPhenomenon.HAZE,
                "precipitation_intensity": 0.0,
                "precipitation_type": PrecipitationIntensity.NONE,
                "visibility": 3000.0,
                "humidity": 55.0,
                "wind_speed": 2.0,
                "wind_direction": 135.0,
                "pressure": 1012.0,
                "aqi": 180,
                "pm25": 120.0,
                "pm10": 160.0,
            },
            "clear": {
                "temperature": 24.0,
                "apparent_temperature": 24.0,
                "weather": WeatherPhenomenon.CLEAR,
                "precipitation_intensity": 0.0,
                "precipitation_type": PrecipitationIntensity.NONE,
                "visibility": 20000.0,
                "humidity": 45.0,
                "wind_speed": 4.0,
                "wind_direction": 160.0,
                "pressure": 1016.0,
                "aqi": 35,
                "pm25": 15.0,
                "pm10": 28.0,
            },
        }

        return scenarios.get(self.scenario, scenarios["default"])
