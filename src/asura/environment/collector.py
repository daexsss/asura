"""Environment data collector - orchestrates all providers"""
import uuid
from datetime import datetime, timezone
from typing import Optional

from asura.domain.models import (
    EnvironmentSnapshot,
    Location,
    WeatherData,
    AstronomyData,
)
from asura.providers.weather.base import WeatherProvider
from asura.providers.weather.caiyun import CaiyunWeatherProvider
from asura.providers.weather.mock import MockWeatherProvider
from asura.providers.astronomy.calculator import AstronomyCalculator
from asura.providers.location.base import LocationProvider
from asura.providers.location.config_location import ConfigLocationProvider
from asura.providers.location.mock import MockLocationProvider
from asura.providers.clock import ClockProvider
from asura.config.settings import settings


class EnvironmentCollector:
    """环境数据收集器 - 协调所有Provider"""

    def __init__(
        self,
        weather_provider: Optional[WeatherProvider] = None,
        location_provider: Optional[LocationProvider] = None,
        use_mock: bool = None,
    ):
        """
        Args:
            weather_provider: 天气Provider（None则自动选择）
            location_provider: 位置Provider（None则自动选择）
            use_mock: 是否使用Mock（None则从配置读取）
        """
        if use_mock is None:
            use_mock = settings.use_mock_providers

        # Initialize providers
        if weather_provider:
            self.weather_provider = weather_provider
        elif use_mock:
            self.weather_provider = MockWeatherProvider()
        else:
            try:
                self.weather_provider = CaiyunWeatherProvider()
            except ValueError:
                print("Warning: Caiyun API token not found, falling back to mock")
                self.weather_provider = MockWeatherProvider()

        if location_provider:
            self.location_provider = location_provider
        elif use_mock:
            self.location_provider = MockLocationProvider()
        else:
            self.location_provider = ConfigLocationProvider()

        self.astronomy_calculator = AstronomyCalculator()
        self.clock = ClockProvider()

    async def collect_snapshot(self) -> EnvironmentSnapshot:
        """收集完整的环境快照"""
        snapshot_id = f"snap_{uuid.uuid4().hex[:12]}"
        timestamp = self.clock.utc_now()

        # Get location
        location = await self.location_provider.get_current_location()

        # Get weather data
        weather_data: Optional[WeatherData] = None
        weather_available = False
        try:
            weather_data = await self.weather_provider.get_current_weather(location)
            weather_available = weather_data is not None
        except Exception as e:
            print(f"Error collecting weather data: {e}")

        # Calculate astronomy data
        astronomy_data: Optional[AstronomyData] = None
        astronomy_available = False
        try:
            astronomy_data = self.astronomy_calculator.calculate(location, timestamp)
            astronomy_available = astronomy_data is not None
        except Exception as e:
            print(f"Error calculating astronomy data: {e}")

        return EnvironmentSnapshot(
            snapshot_id=snapshot_id,
            timestamp=timestamp,
            location=location,
            weather=weather_data,
            astronomy=astronomy_data,
            weather_available=weather_available,
            astronomy_available=astronomy_available,
            location_available=True,
        )
