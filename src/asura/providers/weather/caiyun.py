"""Caiyun Weather API Provider"""
import httpx
from datetime import datetime, timezone, timedelta
from typing import Optional
from tenacity import retry, stop_after_attempt, wait_exponential

from asura.domain.models import WeatherData, Location
from asura.domain.enums import (
    WeatherPhenomenon,
    PrecipitationIntensity,
    DataSource,
)
from asura.config.settings import settings
from .base import WeatherProvider


class CaiyunWeatherProvider(WeatherProvider):
    """彩云天气API Provider"""

    BASE_URL = "https://api.caiyunapp.com/v2.6"

    # Skycon mapping to our enum
    SKYCON_MAP = {
        "CLEAR_DAY": WeatherPhenomenon.CLEAR,
        "CLEAR_NIGHT": WeatherPhenomenon.CLEAR,
        "PARTLY_CLOUDY_DAY": WeatherPhenomenon.PARTLY_CLOUDY,
        "PARTLY_CLOUDY_NIGHT": WeatherPhenomenon.PARTLY_CLOUDY,
        "CLOUDY": WeatherPhenomenon.CLOUDY,
        "LIGHT_HAZE": WeatherPhenomenon.HAZE,
        "MODERATE_HAZE": WeatherPhenomenon.HAZE,
        "HEAVY_HAZE": WeatherPhenomenon.HAZE,
        "LIGHT_RAIN": WeatherPhenomenon.LIGHT_RAIN,
        "MODERATE_RAIN": WeatherPhenomenon.MODERATE_RAIN,
        "HEAVY_RAIN": WeatherPhenomenon.HEAVY_RAIN,
        "STORM_RAIN": WeatherPhenomenon.STORM,
        "FOG": WeatherPhenomenon.FOG,
        "LIGHT_SNOW": WeatherPhenomenon.SNOW,
        "MODERATE_SNOW": WeatherPhenomenon.SNOW,
        "HEAVY_SNOW": WeatherPhenomenon.SNOW,
        "STORM_SNOW": WeatherPhenomenon.SNOW,
        "DUST": WeatherPhenomenon.HAZE,
        "SAND": WeatherPhenomenon.HAZE,
        "WIND": WeatherPhenomenon.CLEAR,
    }

    def __init__(self, api_token: Optional[str] = None):
        self.api_token = api_token or settings.caiyun_api_token
        if not self.api_token:
            raise ValueError("Caiyun API token is required")

    @property
    def name(self) -> str:
        return "CaiyunWeather"

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def get_current_weather(self, location: Location) -> Optional[WeatherData]:
        """获取当前天气"""
        url = f"{self.BASE_URL}/{self.api_token}/{location.longitude},{location.latitude}/realtime"

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url)
                response.raise_for_status()
                data = response.json()

                if data.get("status") != "ok":
                    return None

                realtime = data.get("result", {}).get("realtime", {})
                fetch_time = datetime.now(timezone.utc)

                # Parse server time if available
                server_time_str = data.get("server_time")
                if server_time_str:
                    data_time = datetime.fromtimestamp(server_time_str, tz=timezone.utc)
                else:
                    data_time = fetch_time

                # Extract weather data
                temperature = realtime.get("temperature")
                apparent_temp = realtime.get("apparent_temperature")

                # Skycon (weather phenomenon)
                skycon = realtime.get("skycon", "CLEAR_DAY")
                weather_phenomenon = self.SKYCON_MAP.get(skycon, WeatherPhenomenon.UNKNOWN)

                # Precipitation
                precipitation = realtime.get("precipitation", {})
                precip_intensity = precipitation.get("local", {}).get("intensity", 0.0)
                precip_type = self._classify_precipitation(precip_intensity)

                # Visibility (km to meters)
                visibility_km = realtime.get("visibility")
                visibility = visibility_km * 1000 if visibility_km is not None else None

                # Air quality
                air_quality = realtime.get("air_quality", {})
                aqi_data = air_quality.get("aqi", {})
                aqi = aqi_data.get("chn")
                pm25 = air_quality.get("pm25")
                pm10 = air_quality.get("pm10")

                # Wind
                wind = realtime.get("wind", {})
                wind_speed = wind.get("speed")
                wind_direction = wind.get("direction")

                # Humidity and pressure
                humidity = realtime.get("humidity")
                pressure = realtime.get("pressure")

                # Data valid for 10 minutes
                valid_until = fetch_time + timedelta(minutes=10)

                return WeatherData(
                    temperature=temperature,
                    apparent_temperature=apparent_temp,
                    weather=weather_phenomenon,
                    precipitation_intensity=precip_intensity,
                    precipitation_type=precip_type,
                    visibility=visibility,
                    humidity=humidity * 100 if humidity is not None else None,  # Convert to percentage
                    wind_speed=wind_speed,
                    wind_direction=wind_direction,
                    pressure=pressure,
                    aqi=aqi,
                    pm25=pm25,
                    pm10=pm10,
                    source=DataSource.CAIYUN_WEATHER,
                    data_time=data_time,
                    fetch_time=fetch_time,
                    valid_until=valid_until,
                    location=location,
                )

        except Exception as e:
            print(f"Error fetching Caiyun weather: {e}")
            return None

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def get_daily_forecast(self, location: Location) -> Optional[dict]:
        """获取每日预报（主要用于日出日落）"""
        url = f"{self.BASE_URL}/{self.api_token}/{location.longitude},{location.latitude}/daily"

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url)
                response.raise_for_status()
                data = response.json()

                if data.get("status") != "ok":
                    return None

                return data.get("result", {})

        except Exception as e:
            print(f"Error fetching Caiyun daily forecast: {e}")
            return None

    def _classify_precipitation(self, intensity: float) -> PrecipitationIntensity:
        """分类降水强度"""
        if intensity == 0:
            return PrecipitationIntensity.NONE
        elif intensity < 2.5:
            return PrecipitationIntensity.LIGHT
        elif intensity < 10:
            return PrecipitationIntensity.MODERATE
        elif intensity < 25:
            return PrecipitationIntensity.HEAVY
        else:
            return PrecipitationIntensity.STORM
