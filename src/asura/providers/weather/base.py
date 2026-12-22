"""Weather provider base interface"""
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional

from asura.domain.models import WeatherData, Location


class WeatherProvider(ABC):
    """天气数据提供者基类"""

    @abstractmethod
    async def get_current_weather(self, location: Location) -> Optional[WeatherData]:
        """获取当前天气"""
        pass

    @abstractmethod
    async def get_daily_forecast(self, location: Location) -> Optional[dict]:
        """获取每日预报（用于日出日落等信息）"""
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider名称"""
        pass
