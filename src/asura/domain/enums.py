from enum import Enum


class CoordinateSystem(str, Enum):
    """坐标系统"""
    WGS84 = "WGS84"
    GCJ02 = "GCJ02"


class WeatherPhenomenon(str, Enum):
    """天气现象"""
    CLEAR = "clear"
    PARTLY_CLOUDY = "partly_cloudy"
    CLOUDY = "cloudy"
    LIGHT_RAIN = "light_rain"
    MODERATE_RAIN = "moderate_rain"
    HEAVY_RAIN = "heavy_rain"
    STORM = "storm"
    FOG = "fog"
    HAZE = "haze"
    SNOW = "snow"
    SLEET = "sleet"
    UNKNOWN = "unknown"


class PrecipitationIntensity(str, Enum):
    """降水强度"""
    NONE = "none"
    LIGHT = "light"
    MODERATE = "moderate"
    HEAVY = "heavy"
    STORM = "storm"


class AQILevel(str, Enum):
    """空气质量等级 (中国标准)"""
    EXCELLENT = "excellent"  # 0-50
    GOOD = "good"  # 51-100
    LIGHTLY_POLLUTED = "lightly_polluted"  # 101-150
    MODERATELY_POLLUTED = "moderately_polluted"  # 151-200
    HEAVILY_POLLUTED = "heavily_polluted"  # 201-300
    SEVERELY_POLLUTED = "severely_polluted"  # 301+


class EventType(str, Enum):
    """事件类型"""
    E01_SUNSET_WARNING = "E01_sunset_warning"
    E01_SUNSET_OCCURRED = "E01_sunset_occurred"
    E01_TWILIGHT_END = "E01_twilight_end"
    E02_RAIN_START = "E02_rain_start"
    E02_RAIN_INTENSIFY = "E02_rain_intensify"
    E02_RAIN_STOP = "E02_rain_stop"
    E03_VISIBILITY_DECREASE = "E03_visibility_decrease"
    E03_VISIBILITY_IMPROVE = "E03_visibility_improve"
    E04_AQI_CHANGE = "E04_aqi_change"
    E05_TEMPERATURE_CHANGE = "E05_temperature_change"
    E05_FREEZING_POINT = "E05_freezing_point"
    E06_USER_EMOTION = "E06_user_emotion"


class EventPriority(str, Enum):
    """事件优先级"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class EventAction(str, Enum):
    """事件处理动作"""
    SAY = "say"  # 生成主动发言
    QUEUE = "queue"  # 延迟等待
    IGNORE = "ignore"  # 不发言


class AgentIntent(str, Enum):
    """用户意图"""
    WEATHER_QUERY = "weather_query"
    TEMPERATURE_QUERY = "temperature_query"
    SUNSET_QUERY = "sunset_query"
    VISIBILITY_QUERY = "visibility_query"
    AQI_QUERY = "aqi_query"
    ENVIRONMENT_QUERY = "environment_query"
    OUT_OF_SCOPE = "out_of_scope"
    EMOTION_EXPRESSION = "emotion_expression"
    CAPABILITY_QUESTION = "capability_question"
    CHALLENGE = "challenge"
    GENERAL_CHAT = "general_chat"


class DataSource(str, Enum):
    """数据源"""
    CAIYUN_WEATHER = "caiyun_weather"
    MOCK_WEATHER = "mock_weather"
    ASTRONOMY_CALCULATION = "astronomy_calculation"
    CONFIG_LOCATION = "config_location"
    MOCK_LOCATION = "mock_location"
    SYSTEM_CLOCK = "system_clock"
