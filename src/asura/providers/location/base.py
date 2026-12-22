"""Location provider base interface"""
from abc import ABC, abstractmethod
from asura.domain.models import Location


class LocationProvider(ABC):
    """位置提供者基类"""

    @abstractmethod
    async def get_current_location(self) -> Location:
        """获取当前位置"""
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider名称"""
        pass
