"""Event detectors - deterministic logic for detecting environment events"""
import uuid
from datetime import datetime, timedelta
from typing import Optional, List

from asura.domain.models import (
    EnvironmentSnapshot,
    EnvironmentChange,
    EnvironmentEvent,
)
from asura.domain.enums import EventType, EventPriority
from asura.events.rules import EventRules


class EventDetector:
    """事件检测器 - 纯Python规则，不使用LLM"""

    def __init__(self, rules: EventRules):
        self.rules = rules

    def detect_all(
        self,
        current: EnvironmentSnapshot,
        previous: Optional[EnvironmentSnapshot] = None,
        change: Optional[EnvironmentChange] = None,
    ) -> List[EnvironmentEvent]:
        """检测所有可能的事件"""
        events = []

        # E01: Sunset and twilight
        if self.rules.is_enabled("E01_sunset_twilight"):
            e01_events = self._detect_sunset_twilight(current)
            events.extend(e01_events)

        # E02-E05 require previous snapshot for comparison
        if previous and change:
            # E02: Precipitation
            if self.rules.is_enabled("E02_precipitation"):
                e02_events = self._detect_precipitation(current, previous, change)
                events.extend(e02_events)

            # E03: Visibility
            if self.rules.is_enabled("E03_visibility"):
                e03_events = self._detect_visibility(current, previous, change)
                events.extend(e03_events)

            # E04: Air quality
            if self.rules.is_enabled("E04_air_quality"):
                e04_events = self._detect_air_quality(current, previous, change)
                events.extend(e04_events)

            # E05: Temperature
            if self.rules.is_enabled("E05_temperature"):
                e05_events = self._detect_temperature(current, previous, change)
                events.extend(e05_events)

        # E06: User emotion (handled separately in conversation flow)

        return events

    def _detect_sunset_twilight(
        self,
        current: EnvironmentSnapshot
    ) -> List[EnvironmentEvent]:
        """E01: 检测日落和暮光事件"""
        events = []

        if not current.astronomy_available or not current.astronomy:
            return events

        astro = current.astronomy
        rule = self.rules.get_rule("E01_sunset_twilight")
        warning_minutes = rule.get("conditions", {}).get("sunset_warning_minutes", 10)

        # Sunset warning (10 minutes before sunset)
        if astro.minutes_to_sunset is not None:
            if 0 < astro.minutes_to_sunset <= warning_minutes:
                events.append(EnvironmentEvent(
                    event_id=f"event_{uuid.uuid4().hex[:12]}",
                    event_type=EventType.E01_SUNSET_WARNING,
                    priority=EventPriority.MEDIUM,
                    timestamp=current.timestamp,
                    snapshot=current,
                    facts={
                        "minutes_to_sunset": astro.minutes_to_sunset,
                        "sunset_time": astro.sunset.isoformat(),
                        "solar_elevation": astro.current_solar_elevation,
                    }
                ))

        # Sunset just occurred (within last minute)
        now = current.timestamp
        if astro.sunset:
            time_since_sunset = (now - astro.sunset).total_seconds() / 60
            if 0 <= time_since_sunset <= 2:  # Within 2 minutes after sunset
                events.append(EnvironmentEvent(
                    event_id=f"event_{uuid.uuid4().hex[:12]}",
                    event_type=EventType.E01_SUNSET_OCCURRED,
                    priority=EventPriority.MEDIUM,
                    timestamp=current.timestamp,
                    snapshot=current,
                    facts={
                        "sunset_time": astro.sunset.isoformat(),
                        "minutes_to_twilight_end": astro.minutes_to_civil_twilight_end,
                        "civil_twilight_end": astro.civil_twilight_end.isoformat(),
                    }
                ))

        # Civil twilight ending soon
        if astro.minutes_to_civil_twilight_end is not None:
            if 0 < astro.minutes_to_civil_twilight_end <= 5:
                events.append(EnvironmentEvent(
                    event_id=f"event_{uuid.uuid4().hex[:12]}",
                    event_type=EventType.E01_TWILIGHT_END,
                    priority=EventPriority.MEDIUM,
                    timestamp=current.timestamp,
                    snapshot=current,
                    facts={
                        "minutes_to_twilight_end": astro.minutes_to_civil_twilight_end,
                        "twilight_end_time": astro.civil_twilight_end.isoformat(),
                    }
                ))

        return events

    def _detect_precipitation(
        self,
        current: EnvironmentSnapshot,
        previous: EnvironmentSnapshot,
        change: EnvironmentChange
    ) -> List[EnvironmentEvent]:
        """E02: 检测降雨变化"""
        events = []

        if not current.weather_available or not previous.weather_available:
            return events

        if not current.weather or not previous.weather:
            return events

        curr_precip = current.weather.precipitation_intensity or 0.0
        prev_precip = previous.weather.precipitation_intensity or 0.0

        rule = self.rules.get_rule("E02_precipitation")
        threshold = rule.get("conditions", {}).get("intensity_threshold_mm", 2.5)

        # Rain start
        if prev_precip == 0 and curr_precip > 0:
            events.append(EnvironmentEvent(
                event_id=f"event_{uuid.uuid4().hex[:12]}",
                event_type=EventType.E02_RAIN_START,
                priority=EventPriority.HIGH,
                timestamp=current.timestamp,
                snapshot=current,
                change=change,
                facts={
                    "precipitation_intensity": curr_precip,
                    "precipitation_type": current.weather.precipitation_type.value if current.weather.precipitation_type else None,
                    "visibility": current.weather.visibility,
                    "weather": current.weather.weather.value if current.weather.weather else None,
                }
            ))

        # Rain stop
        elif prev_precip > 0 and curr_precip == 0:
            events.append(EnvironmentEvent(
                event_id=f"event_{uuid.uuid4().hex[:12]}",
                event_type=EventType.E02_RAIN_STOP,
                priority=EventPriority.HIGH,
                timestamp=current.timestamp,
                snapshot=current,
                change=change,
                facts={
                    "previous_intensity": prev_precip,
                }
            ))

        # Rain intensify
        elif prev_precip > 0 and curr_precip > prev_precip:
            if curr_precip - prev_precip >= threshold:
                events.append(EnvironmentEvent(
                    event_id=f"event_{uuid.uuid4().hex[:12]}",
                    event_type=EventType.E02_RAIN_INTENSIFY,
                    priority=EventPriority.HIGH,
                    timestamp=current.timestamp,
                    snapshot=current,
                    change=change,
                    facts={
                        "previous_intensity": prev_precip,
                        "current_intensity": curr_precip,
                        "increase": curr_precip - prev_precip,
                        "visibility": current.weather.visibility,
                    }
                ))

        return events

    def _detect_visibility(
        self,
        current: EnvironmentSnapshot,
        previous: EnvironmentSnapshot,
        change: EnvironmentChange
    ) -> List[EnvironmentEvent]:
        """E03: 检测能见度变化"""
        events = []

        if not current.weather_available or not previous.weather_available:
            return events

        if not current.weather or not previous.weather:
            return events

        curr_vis = current.weather.visibility
        prev_vis = previous.weather.visibility

        if curr_vis is None or prev_vis is None:
            return events

        rule = self.rules.get_rule("E03_visibility")
        thresholds = rule.get("thresholds", [1000, 500, 200])
        min_change = rule.get("conditions", {}).get("minimum_change_meters", 200)

        # Visibility decreased significantly
        if curr_vis < prev_vis:
            decrease = prev_vis - curr_vis
            if decrease >= min_change:
                # Find which threshold was crossed
                crossed_threshold = None
                for threshold in sorted(thresholds, reverse=True):
                    if prev_vis > threshold >= curr_vis:
                        crossed_threshold = threshold
                        break

                events.append(EnvironmentEvent(
                    event_id=f"event_{uuid.uuid4().hex[:12]}",
                    event_type=EventType.E03_VISIBILITY_DECREASE,
                    priority=EventPriority.HIGH,
                    timestamp=current.timestamp,
                    snapshot=current,
                    change=change,
                    facts={
                        "previous_visibility": prev_vis,
                        "current_visibility": curr_vis,
                        "decrease": decrease,
                        "crossed_threshold": crossed_threshold,
                        "weather": current.weather.weather.value if current.weather.weather else None,
                        "precipitation": current.weather.precipitation_intensity,
                    }
                ))

        return events

    def _detect_air_quality(
        self,
        current: EnvironmentSnapshot,
        previous: EnvironmentSnapshot,
        change: EnvironmentChange
    ) -> List[EnvironmentEvent]:
        """E04: 检测空气质量变化"""
        events = []

        if not current.weather_available or not previous.weather_available:
            return events

        if not current.weather or not previous.weather:
            return events

        curr_aqi = current.weather.aqi
        prev_aqi = previous.weather.aqi

        if curr_aqi is None or prev_aqi is None:
            return events

        curr_level = current.weather.get_aqi_level()
        prev_level = previous.weather.get_aqi_level()

        if curr_level != prev_level:
            # Check if it's a significant change (skip at least one level)
            rule = self.rules.get_rule("E04_air_quality")
            min_level_jump = rule.get("conditions", {}).get("minimum_level_jump", 1)

            level_order = ["excellent", "good", "lightly_polluted", "moderately_polluted", "heavily_polluted", "severely_polluted"]
            prev_idx = level_order.index(prev_level.value) if prev_level else 0
            curr_idx = level_order.index(curr_level.value) if curr_level else 0

            if abs(curr_idx - prev_idx) >= min_level_jump:
                events.append(EnvironmentEvent(
                    event_id=f"event_{uuid.uuid4().hex[:12]}",
                    event_type=EventType.E04_AQI_CHANGE,
                    priority=EventPriority.LOW,
                    timestamp=current.timestamp,
                    snapshot=current,
                    change=change,
                    facts={
                        "previous_aqi": prev_aqi,
                        "current_aqi": curr_aqi,
                        "previous_level": prev_level.value if prev_level else None,
                        "current_level": curr_level.value if curr_level else None,
                        "pm25": current.weather.pm25,
                        "pm10": current.weather.pm10,
                    }
                ))

        return events

    def _detect_temperature(
        self,
        current: EnvironmentSnapshot,
        previous: EnvironmentSnapshot,
        change: EnvironmentChange
    ) -> List[EnvironmentEvent]:
        """E05: 检测温度变化"""
        events = []

        if not current.weather_available or not previous.weather_available:
            return events

        if not current.weather or not previous.weather:
            return events

        curr_temp = current.weather.temperature
        prev_temp = previous.weather.temperature

        if curr_temp is None or prev_temp is None:
            return events

        rule = self.rules.get_rule("E05_temperature")
        threshold = rule.get("conditions", {}).get("threshold_celsius", 5)
        detect_freezing = rule.get("conditions", {}).get("detect_freezing_point", True)

        temp_delta = curr_temp - prev_temp

        # Significant temperature change
        if abs(temp_delta) >= threshold:
            events.append(EnvironmentEvent(
                event_id=f"event_{uuid.uuid4().hex[:12]}",
                event_type=EventType.E05_TEMPERATURE_CHANGE,
                priority=EventPriority.LOW,
                timestamp=current.timestamp,
                snapshot=current,
                change=change,
                facts={
                    "previous_temperature": prev_temp,
                    "current_temperature": curr_temp,
                    "delta": temp_delta,
                    "apparent_temperature": current.weather.apparent_temperature,
                }
            ))

        # Freezing point crossing
        if detect_freezing:
            if (prev_temp > 0 >= curr_temp) or (prev_temp < 0 <= curr_temp):
                events.append(EnvironmentEvent(
                    event_id=f"event_{uuid.uuid4().hex[:12]}",
                    event_type=EventType.E05_FREEZING_POINT,
                    priority=EventPriority.MEDIUM,
                    timestamp=current.timestamp,
                    snapshot=current,
                    change=change,
                    facts={
                        "previous_temperature": prev_temp,
                        "current_temperature": curr_temp,
                        "crossing_direction": "below_freezing" if curr_temp < 0 else "above_freezing",
                    }
                ))

        return events
