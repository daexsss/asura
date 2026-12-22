"""System clock provider"""
from datetime import datetime
import pytz
from asura.config.settings import settings


class ClockProvider:
    """系统时钟Provider"""

    def __init__(self, timezone_str: str = None):
        """
        Args:
            timezone_str: 时区字符串，如 'Asia/Shanghai'
        """
        self.timezone_str = timezone_str or settings.default_timezone
        self.timezone = pytz.timezone(self.timezone_str)

    def now(self) -> datetime:
        """获取当前时间（带时区）"""
        return datetime.now(self.timezone)

    def utc_now(self) -> datetime:
        """获取当前UTC时间"""
        return datetime.now(pytz.UTC)

    @property
    def name(self) -> str:
        return "SystemClock"
