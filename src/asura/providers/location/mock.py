"""Mock location provider for testing"""
from datetime import datetime, timezone

from asura.domain.models import Location
from asura.domain.enums import CoordinateSystem, DataSource
from .base import LocationProvider


class MockLocationProvider(LocationProvider):
    """模拟位置Provider"""

    def __init__(self, latitude: float = 39.9042, longitude: float = 116.4074):
        """
        Args:
            latitude: 纬度（默认北京）
            longitude: 经度
        """
        self.latitude = latitude
        self.longitude = longitude

    @property
    def name(self) -> str:
        return "MockLocation"

    async def get_current_location(self) -> Location:
        """获取模拟位置"""
        return Location(
            latitude=self.latitude,
            longitude=self.longitude,
            coordinate_system=CoordinateSystem.GCJ02,
            altitude=50.0,  # Mock altitude
            source=DataSource.MOCK_LOCATION,
            timestamp=datetime.now(timezone.utc),
        )
