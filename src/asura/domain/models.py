from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator
from .enums import (
    WeatherPhenomenon,
    PrecipitationIntensity,
    AQILevel,
    EventType,
    EventPriority,
    EventAction,
    DataSource,
    AgentIntent,
    CoordinateSystem,
)


class Location(BaseModel):
    """地理位置"""
    latitude: float
    longitude: float
    coordinate_system: CoordinateSystem = CoordinateSystem.GCJ02
    altitude: Optional[float] = None
    source: DataSource
    timestamp: datetime


class WeatherData(BaseModel):
    """天气数据"""
    temperature: Optional[float] = None  # 摄氏度
    apparent_temperature: Optional[float] = None  # 体感温度
    weather: Optional[WeatherPhenomenon] = None
    precipitation_intensity: Optional[float] = None  # mm/h
    precipitation_type: Optional[PrecipitationIntensity] = None
    visibility: Optional[float] = None  # 米
    humidity: Optional[float] = None  # 百分比
    wind_speed: Optional[float] = None  # m/s
    wind_direction: Optional[float] = None  # 度
    pressure: Optional[float] = None  # hPa

    # 空气质量
    aqi: Optional[int] = None
    aqi_level: Optional[AQILevel] = None
    pm25: Optional[float] = None
    pm10: Optional[float] = None

    # 元数据
    source: DataSource
    data_time: datetime  # 数据生成时间
    fetch_time: datetime  # 数据获取时间
    valid_until: Optional[datetime] = None  # 数据有效期
    location: Location

    @property
    def is_valid(self) -> bool:
        """数据是否有效"""
        if self.valid_until is None:
            return True
        return datetime.now(self.valid_until.tzinfo) < self.valid_until

    @property
    def is_stale(self) -> bool:
        """数据是否过期"""
        return not self.is_valid

    @property
    def age_seconds(self) -> float:
        """数据年龄（秒）"""
        return (datetime.now(self.fetch_time.tzinfo) - self.fetch_time).total_seconds()

    def get_aqi_level(self) -> Optional[AQILevel]:
        """根据AQI值获取等级"""
        if self.aqi is None:
            return None
        if self.aqi <= 50:
            return AQILevel.EXCELLENT
        elif self.aqi <= 100:
            return AQILevel.GOOD
        elif self.aqi <= 150:
            return AQILevel.LIGHTLY_POLLUTED
        elif self.aqi <= 200:
            return AQILevel.MODERATELY_POLLUTED
        elif self.aqi <= 300:
            return AQILevel.HEAVILY_POLLUTED
        else:
            return AQILevel.SEVERELY_POLLUTED


class AstronomyData(BaseModel):
    """天文数据"""
    date: datetime
    location: Location

    sunrise: datetime
    sunset: datetime
    solar_noon: datetime

    # 民用暮光
    civil_twilight_begin: datetime
    civil_twilight_end: datetime

    # 航海暮光
    nautical_twilight_begin: datetime
    nautical_twilight_end: datetime

    # 天文暮光
    astronomical_twilight_begin: datetime
    astronomical_twilight_end: datetime

    # 当前状态
    current_solar_elevation: Optional[float] = None  # 太阳高度角
    minutes_to_sunset: Optional[float] = None
    minutes_to_civil_twilight_end: Optional[float] = None

    source: DataSource
    calculated_at: datetime

    def update_current_state(self, current_time: datetime):
        """更新当前状态"""
        if current_time < self.sunset:
            self.minutes_to_sunset = (self.sunset - current_time).total_seconds() / 60
        else:
            self.minutes_to_sunset = None

        if current_time < self.civil_twilight_end:
            self.minutes_to_civil_twilight_end = (
                self.civil_twilight_end - current_time
            ).total_seconds() / 60
        else:
            self.minutes_to_civil_twilight_end = None


class EnvironmentSnapshot(BaseModel):
    """环境快照"""
    snapshot_id: str
    timestamp: datetime
    location: Location

    # 天气数据
    weather: Optional[WeatherData] = None

    # 天文数据
    astronomy: Optional[AstronomyData] = None

    # 数据有效性标记
    weather_available: bool = False
    astronomy_available: bool = False
    location_available: bool = True

    @property
    def all_data_valid(self) -> bool:
        """所有数据是否有效"""
        checks = []
        if self.weather:
            checks.append(self.weather.is_valid)
        if self.astronomy:
            checks.append(True)  # Astronomy data doesn't expire within a day
        return all(checks) if checks else False

    @property
    def has_stale_data(self) -> bool:
        """是否包含过期数据"""
        if self.weather and self.weather.is_stale:
            return True
        return False


class EnvironmentChange(BaseModel):
    """环境变化"""
    change_id: str
    timestamp: datetime

    from_snapshot: EnvironmentSnapshot
    to_snapshot: EnvironmentSnapshot

    # 变化摘要
    temperature_delta: Optional[float] = None
    weather_changed: bool = False
    precipitation_changed: bool = False
    visibility_delta: Optional[float] = None
    aqi_delta: Optional[int] = None

    significant_changes: List[str] = Field(default_factory=list)

    def analyze(self):
        """分析变化"""
        changes = []

        # 温度变化
        if (self.from_snapshot.weather and self.to_snapshot.weather and
            self.from_snapshot.weather.temperature is not None and
            self.to_snapshot.weather.temperature is not None):
            delta = self.to_snapshot.weather.temperature - self.from_snapshot.weather.temperature
            self.temperature_delta = delta
            if abs(delta) >= 5:
                changes.append(f"temperature_change_{delta:+.1f}C")

        # 天气现象变化
        if (self.from_snapshot.weather and self.to_snapshot.weather and
            self.from_snapshot.weather.weather != self.to_snapshot.weather.weather):
            self.weather_changed = True
            changes.append(f"weather_change_{self.from_snapshot.weather.weather}_to_{self.to_snapshot.weather.weather}")

        # 降水变化
        if (self.from_snapshot.weather and self.to_snapshot.weather):
            from_precip = self.from_snapshot.weather.precipitation_intensity or 0
            to_precip = self.to_snapshot.weather.precipitation_intensity or 0
            if (from_precip == 0 and to_precip > 0) or (from_precip > 0 and to_precip == 0) or abs(to_precip - from_precip) > 2.5:
                self.precipitation_changed = True
                changes.append(f"precipitation_change_{from_precip}_to_{to_precip}")

        # 能见度变化
        if (self.from_snapshot.weather and self.to_snapshot.weather and
            self.from_snapshot.weather.visibility is not None and
            self.to_snapshot.weather.visibility is not None):
            delta = self.to_snapshot.weather.visibility - self.from_snapshot.weather.visibility
            self.visibility_delta = delta
            if abs(delta) >= 200:
                changes.append(f"visibility_change_{delta:+.0f}m")

        # AQI变化
        if (self.from_snapshot.weather and self.to_snapshot.weather and
            self.from_snapshot.weather.aqi is not None and
            self.to_snapshot.weather.aqi is not None):
            delta = self.to_snapshot.weather.aqi - self.from_snapshot.weather.aqi
            self.aqi_delta = delta
            from_level = self.from_snapshot.weather.get_aqi_level()
            to_level = self.to_snapshot.weather.get_aqi_level()
            if from_level != to_level:
                changes.append(f"aqi_level_change_{from_level}_to_{to_level}")

        self.significant_changes = changes


class EnvironmentEvent(BaseModel):
    """环境事件"""
    event_id: str
    event_type: EventType
    priority: EventPriority
    timestamp: datetime

    # 事件上下文
    snapshot: EnvironmentSnapshot
    change: Optional[EnvironmentChange] = None

    # 事件事实
    facts: Dict[str, Any] = Field(default_factory=dict)

    # 事件元数据
    cooldown_until: Optional[datetime] = None
    processed: bool = False
    action_taken: Optional[EventAction] = None
    agent_response: Optional[str] = None

    @property
    def is_cooled_down(self) -> bool:
        """冷却是否结束"""
        if self.cooldown_until is None:
            return True
        return datetime.now(self.cooldown_until.tzinfo) >= self.cooldown_until


class ConversationMessage(BaseModel):
    """对话消息"""
    message_id: str
    session_id: str
    timestamp: datetime

    role: str  # "user" or "assistant"
    content: str

    # 上下文
    snapshot: Optional[EnvironmentSnapshot] = None
    detected_intent: Optional[AgentIntent] = None

    # 元数据
    data_sources_used: List[DataSource] = Field(default_factory=list)
    facts_used: List[str] = Field(default_factory=list)


class AgentResponse(BaseModel):
    """Agent响应"""
    response_id: str
    timestamp: datetime

    # 决策
    should_speak: bool
    action: EventAction

    # 输出
    text: Optional[str] = None
    explanation: Optional[str] = None

    # 使用的数据
    data_sources: List[DataSource] = Field(default_factory=list)
    facts_used: List[str] = Field(default_factory=list)

    # 验证
    passed_guard: bool = True
    guard_warnings: List[str] = Field(default_factory=list)


class ConversationContext(BaseModel):
    """对话上下文"""
    session_id: str
    messages: List[ConversationMessage] = Field(default_factory=list)
    current_snapshot: Optional[EnvironmentSnapshot] = None
    user_preferences: Dict[str, Any] = Field(default_factory=dict)

    def add_message(self, message: ConversationMessage):
        """添加消息"""
        self.messages.append(message)
        # 保留最近20条消息
        if len(self.messages) > 20:
            self.messages = self.messages[-20:]
