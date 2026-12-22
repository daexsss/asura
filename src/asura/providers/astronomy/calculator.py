"""Astronomy calculations using astral library"""
from datetime import datetime, timezone, timedelta
from typing import Optional
from astral import LocationInfo
from astral.sun import sun, elevation
import math

from asura.domain.models import AstronomyData, Location
from asura.domain.enums import DataSource


class AstronomyCalculator:
    """天文计算器 - 使用astral库计算日出日落等"""

    def calculate(self, location: Location, date: Optional[datetime] = None) -> AstronomyData:
        """
        计算指定位置和日期的天文数据

        Args:
            location: 地理位置
            date: 日期（默认为当前日期）
        """
        if date is None:
            date = datetime.now(timezone.utc)

        # 确保date有时区信息
        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)

        # Create astral LocationInfo
        loc = LocationInfo(
            name="Current",
            region="",
            timezone="UTC",
            latitude=location.latitude,
            longitude=location.longitude,
        )

        # Calculate sun times for the date
        s = sun(loc.observer, date=date.date(), tzinfo=timezone.utc)

        # Calculate current solar elevation
        current_elevation = elevation(loc.observer, dateandtime=date)

        # Create astronomy data
        astro_data = AstronomyData(
            date=date,
            location=location,
            sunrise=s["sunrise"],
            sunset=s["sunset"],
            solar_noon=s["noon"],
            civil_twilight_begin=s["dawn"],
            civil_twilight_end=s["dusk"],
            nautical_twilight_begin=self._calculate_nautical_dawn(loc, date),
            nautical_twilight_end=self._calculate_nautical_dusk(loc, date),
            astronomical_twilight_begin=self._calculate_astronomical_dawn(loc, date),
            astronomical_twilight_end=self._calculate_astronomical_dusk(loc, date),
            current_solar_elevation=current_elevation,
            source=DataSource.ASTRONOMY_CALCULATION,
            calculated_at=datetime.now(timezone.utc),
        )

        # Update current state
        astro_data.update_current_state(date)

        return astro_data

    def _calculate_nautical_dawn(self, loc: LocationInfo, date: datetime) -> datetime:
        """计算航海晨光（太阳在地平线下12度）"""
        try:
            from astral.sun import time_at_elevation
            # Nautical twilight: sun at -12 degrees
            return time_at_elevation(
                loc.observer,
                -12,
                date.date(),
                direction="rising",
                tzinfo=timezone.utc
            )
        except Exception:
            # Fallback: dawn - 30 minutes
            s = sun(loc.observer, date=date.date(), tzinfo=timezone.utc)
            return s["dawn"] - timedelta(minutes=30)

    def _calculate_nautical_dusk(self, loc: LocationInfo, date: datetime) -> datetime:
        """计算航海暮光（太阳在地平线下12度）"""
        try:
            from astral.sun import time_at_elevation
            return time_at_elevation(
                loc.observer,
                -12,
                date.date(),
                direction="setting",
                tzinfo=timezone.utc
            )
        except Exception:
            # Fallback: dusk + 30 minutes
            s = sun(loc.observer, date=date.date(), tzinfo=timezone.utc)
            return s["dusk"] + timedelta(minutes=30)

    def _calculate_astronomical_dawn(self, loc: LocationInfo, date: datetime) -> datetime:
        """计算天文晨光（太阳在地平线下18度）"""
        try:
            from astral.sun import time_at_elevation
            return time_at_elevation(
                loc.observer,
                -18,
                date.date(),
                direction="rising",
                tzinfo=timezone.utc
            )
        except Exception:
            # Fallback: dawn - 60 minutes
            s = sun(loc.observer, date=date.date(), tzinfo=timezone.utc)
            return s["dawn"] - timedelta(minutes=60)

    def _calculate_astronomical_dusk(self, loc: LocationInfo, date: datetime) -> datetime:
        """计算天文暮光（太阳在地平线下18度）"""
        try:
            from astral.sun import time_at_elevation
            return time_at_elevation(
                loc.observer,
                -18,
                date.date(),
                direction="setting",
                tzinfo=timezone.utc
            )
        except Exception:
            # Fallback: dusk + 60 minutes
            s = sun(loc.observer, date=date.date(), tzinfo=timezone.utc)
            return s["dusk"] + timedelta(minutes=60)
