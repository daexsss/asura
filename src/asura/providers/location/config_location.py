"""Config-based location provider"""
from datetime import datetime, timezone

from asura.domain.models import Location
from asura.domain.enums import CoordinateSystem, DataSource
from asura.config.settings import settings
from .base import LocationProvider


class ConfigLocationProvider(LocationProvider):
    """从配置文件读取位置"""

    @property
    def name(self) -> str:
        return "ConfigLocation"

    async def get_current_location(self) -> Location:
        """获取配置的位置"""
        coord_system = CoordinateSystem.GCJ02
        if settings.default_coordinate_system == "WGS84":
            coord_system = CoordinateSystem.WGS84

        return Location(
            latitude=settings.default_latitude,
            longitude=settings.default_longitude,
            coordinate_system=coord_system,
            altitude=None,
            source=DataSource.CONFIG_LOCATION,
            timestamp=datetime.now(timezone.utc),
        )
