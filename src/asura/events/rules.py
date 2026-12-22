"""Event rules loader and manager"""
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from asura.config.settings import settings


class EventRules:
    """事件规则管理器"""

    def __init__(self, rules_path: Optional[Path] = None):
        """
        Args:
            rules_path: 规则文件路径（None则使用默认）
        """
        if rules_path is None:
            rules_path = settings.config_dir / "event_rules.yaml"

        self.rules_path = rules_path
        self.rules: Dict[str, Any] = {}
        self.global_config: Dict[str, Any] = {}
        self._load_rules()

    def _load_rules(self):
        """加载规则文件"""
        try:
            with open(self.rules_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)

            self.rules = data.get("events", {})
            self.global_config = data.get("global", {})
        except Exception as e:
            print(f"Error loading event rules: {e}")
            # Use default rules if file not found
            self._load_default_rules()

    def _load_default_rules(self):
        """加载默认规则"""
        self.rules = {
            "E01_sunset_twilight": {
                "enabled": True,
                "conditions": {
                    "sunset_warning_minutes": 10,
                    "twilight_end_tracking": True,
                },
                "cooldown_seconds": 43200,
                "priority": "medium",
            },
            "E02_precipitation": {
                "enabled": True,
                "conditions": {
                    "detect_rain_start": True,
                    "detect_rain_stop": True,
                    "detect_intensity_increase": True,
                    "intensity_threshold_mm": 2.5,
                },
                "cooldown_seconds": 1800,
                "priority": "high",
            },
            "E03_visibility": {
                "enabled": True,
                "thresholds": [1000, 500, 200],
                "conditions": {
                    "detect_decrease": True,
                    "detect_improvement": False,
                    "minimum_change_meters": 200,
                },
                "cooldown_seconds": 1800,
                "priority": "high",
            },
            "E04_air_quality": {
                "enabled": True,
                "conditions": {
                    "detect_level_change": True,
                    "minimum_level_jump": 1,
                },
                "cooldown_seconds": 3600,
                "priority": "low",
            },
            "E05_temperature": {
                "enabled": True,
                "conditions": {
                    "detect_significant_change": True,
                    "threshold_celsius": 5,
                    "detect_freezing_point": True,
                },
                "cooldown_seconds": 3600,
                "priority": "low",
            },
            "E06_user_emotion": {
                "enabled": True,
                "conditions": {
                    "explicit_text_only": True,
                    "no_silence_inference": True,
                },
                "cooldown_seconds": 0,
                "priority": "high",
            },
        }

        self.global_config = {
            "max_events_per_minute": 2,
            "data_staleness_seconds": 900,
            "event_deduplication": True,
            "multi_event_merging": True,
            "data_jitter_filter_seconds": 120,
        }

    def get_rule(self, event_type_key: str) -> Optional[Dict[str, Any]]:
        """获取特定事件的规则"""
        return self.rules.get(event_type_key)

    def is_enabled(self, event_type_key: str) -> bool:
        """事件类型是否启用"""
        rule = self.get_rule(event_type_key)
        return rule.get("enabled", False) if rule else False

    def get_cooldown(self, event_type_key: str) -> int:
        """获取冷却时间（秒）"""
        rule = self.get_rule(event_type_key)
        return rule.get("cooldown_seconds", 1800) if rule else 1800

    def get_priority(self, event_type_key: str) -> str:
        """获取优先级"""
        rule = self.get_rule(event_type_key)
        return rule.get("priority", "medium") if rule else "medium"

    def get_global_config(self, key: str, default: Any = None) -> Any:
        """获取全局配置"""
        return self.global_config.get(key, default)
