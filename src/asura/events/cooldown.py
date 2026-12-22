"""Event cooldown and deduplication manager"""
from datetime import datetime, timedelta
from typing import Dict, Optional
from collections import defaultdict

from asura.domain.models import EnvironmentEvent
from asura.domain.enums import EventType
from asura.events.rules import EventRules


class CooldownManager:
    """事件冷却和去重管理器"""

    def __init__(self, rules: EventRules):
        self.rules = rules
        # Track last fire time for each event type
        self.last_fired: Dict[EventType, datetime] = {}
        # Track event signatures for deduplication
        self.recent_signatures: Dict[str, datetime] = {}

    def is_cooled_down(self, event: EnvironmentEvent) -> bool:
        """检查事件是否已冷却"""
        event_type = event.event_type

        if event_type not in self.last_fired:
            return True

        last_time = self.last_fired[event_type]
        cooldown_seconds = self._get_cooldown_for_event(event)

        if cooldown_seconds == 0:
            return True  # No cooldown

        elapsed = (event.timestamp - last_time).total_seconds()
        return elapsed >= cooldown_seconds

    def is_duplicate(self, event: EnvironmentEvent, window_seconds: int = 120) -> bool:
        """检查是否为重复事件（基于事件签名）"""
        signature = self._get_event_signature(event)

        if signature in self.recent_signatures:
            last_time = self.recent_signatures[signature]
            elapsed = (event.timestamp - last_time).total_seconds()
            if elapsed < window_seconds:
                return True

        return False

    def mark_fired(self, event: EnvironmentEvent):
        """标记事件已触发"""
        event_type = event.event_type
        self.last_fired[event_type] = event.timestamp

        # Also update signature
        signature = self._get_event_signature(event)
        self.recent_signatures[signature] = event.timestamp

        # Clean up old signatures
        self._cleanup_old_signatures()

    def _get_cooldown_for_event(self, event: EnvironmentEvent) -> int:
        """获取事件的冷却时间"""
        # Map event type to rule key
        type_to_rule_key = {
            EventType.E01_SUNSET_WARNING: "E01_sunset_twilight",
            EventType.E01_SUNSET_OCCURRED: "E01_sunset_twilight",
            EventType.E01_TWILIGHT_END: "E01_sunset_twilight",
            EventType.E02_RAIN_START: "E02_precipitation",
            EventType.E02_RAIN_INTENSIFY: "E02_precipitation",
            EventType.E02_RAIN_STOP: "E02_precipitation",
            EventType.E03_VISIBILITY_DECREASE: "E03_visibility",
            EventType.E03_VISIBILITY_IMPROVE: "E03_visibility",
            EventType.E04_AQI_CHANGE: "E04_air_quality",
            EventType.E05_TEMPERATURE_CHANGE: "E05_temperature",
            EventType.E05_FREEZING_POINT: "E05_temperature",
            EventType.E06_USER_EMOTION: "E06_user_emotion",
        }

        rule_key = type_to_rule_key.get(event.event_type)
        if rule_key:
            return self.rules.get_cooldown(rule_key)

        return 1800  # Default 30 minutes

    def _get_event_signature(self, event: EnvironmentEvent) -> str:
        """生成事件签名用于去重"""
        # Basic signature: event type
        sig_parts = [event.event_type.value]

        # Add key facts to make signature more specific
        facts = event.facts

        if event.event_type in [EventType.E03_VISIBILITY_DECREASE]:
            # For visibility, include the threshold crossed
            if "crossed_threshold" in facts and facts["crossed_threshold"]:
                sig_parts.append(f"threshold_{facts['crossed_threshold']}")

        elif event.event_type in [EventType.E04_AQI_CHANGE]:
            # For AQI, include the level change
            if "current_level" in facts:
                sig_parts.append(f"level_{facts['current_level']}")

        return ":".join(sig_parts)

    def _cleanup_old_signatures(self):
        """清理过期的签名记录"""
        now = datetime.now()
        cutoff = now - timedelta(hours=1)

        to_remove = [
            sig for sig, timestamp in self.recent_signatures.items()
            if timestamp < cutoff
        ]

        for sig in to_remove:
            del self.recent_signatures[sig]
