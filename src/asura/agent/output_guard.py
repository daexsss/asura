"""Output guard - validates agent responses for safety and accuracy"""
from typing import List, Tuple, Optional
from asura.domain.models import EnvironmentSnapshot, AgentResponse


class OutputGuard:
    """输出守卫 - 验证Agent响应的安全性和准确性"""

    # Forbidden claims (things we don't have access to)
    VEHICLE_STATE_KEYWORDS = [
        "车速", "speed", "油量", "fuel", "档位", "gear",
        "刹车", "brake", "油门", "throttle", "转向灯", "blinker",
        "雾灯", "fog light", "大灯", "headlight", "引擎", "engine",
        "胎压", "tire pressure", "方向盘", "steering"
    ]

    # Out of scope capabilities
    OUT_OF_SCOPE_ACTIONS = [
        "帮你点", "帮你买", "为你订", "给你叫",
        "帮你播放", "为你放", "给你找歌",
        "帮你导航", "为你规划", "给你设置"
    ]

    def validate(
        self,
        text: str,
        snapshot: Optional[EnvironmentSnapshot] = None,
        is_safety_critical: bool = False
    ) -> Tuple[bool, List[str]]:
        """
        验证输出文本

        Args:
            text: 待验证的文本
            snapshot: 环境快照（用于验证数据引用）
            is_safety_critical: 是否为安全关键信息

        Returns:
            (is_valid, warnings) - 是否通过验证，以及警告列表
        """
        warnings = []

        # Check for vehicle state claims
        if self._claims_vehicle_state(text):
            warnings.append("Claims vehicle state without access")

        # Check for out-of-scope action offers
        if self._offers_out_of_scope_actions(text):
            warnings.append("Offers out-of-scope actions")

        # Check for data fabrication
        if snapshot and self._fabricates_data(text, snapshot):
            warnings.append("May fabricate environmental data")

        # Check safety message clarity
        if is_safety_critical and self._safety_message_unclear(text):
            warnings.append("Safety message lacks clarity")

        # Check for excessive length
        if self._too_verbose(text):
            warnings.append("Response too verbose for driving context")

        # Determine if valid
        # Critical failures: vehicle state claims, out of scope actions, data fabrication
        critical_failures = [
            w for w in warnings
            if any(x in w for x in ["vehicle state", "out-of-scope", "fabricate"])
        ]

        is_valid = len(critical_failures) == 0

        return is_valid, warnings

    def _claims_vehicle_state(self, text: str) -> bool:
        """检查是否声称掌握车辆状态"""
        # Look for patterns like "你的车速" "你的油量" "雾灯已开"
        for keyword in self.VEHICLE_STATE_KEYWORDS:
            if keyword in text:
                # Check context - is it claiming knowledge?
                if any(claim in text for claim in ["已经", "现在是", "当前", "目前是"]):
                    # But allow disclaimers
                    if any(disclaimer in text for disclaimer in ["没有", "无法", "暂时", "不能"]):
                        continue
                    return True
        return False

    def _offers_out_of_scope_actions(self, text: str) -> bool:
        """检查是否提供范围外的操作"""
        return any(action in text for action in self.OUT_OF_SCOPE_ACTIONS)

    def _fabricates_data(self, text: str, snapshot: EnvironmentSnapshot) -> bool:
        """检查是否编造数据"""
        # This is a heuristic check - look for specific numeric claims
        # and verify they match snapshot data

        # Check temperature claims
        if "度" in text or "温度" in text or "°C" in text:
            if snapshot.weather and snapshot.weather.temperature is None:
                # Claiming temperature without data
                import re
                temp_patterns = [r'(\d+)\s*度', r'(\d+)\s*°C', r'温度\s*(\d+)']
                for pattern in temp_patterns:
                    if re.search(pattern, text):
                        return True

        # Check AQI claims
        if "AQI" in text or "空气质量" in text:
            if snapshot.weather and snapshot.weather.aqi is None:
                import re
                if re.search(r'AQI\s*\d+', text):
                    return True

        # Check visibility claims
        if "能见度" in text or "visibility" in text:
            if snapshot.weather and snapshot.weather.visibility is None:
                import re
                if re.search(r'\d+\s*米', text):
                    return True

        return False

    def _safety_message_unclear(self, text: str) -> bool:
        """检查安全信息是否清晰"""
        # Safety messages should be direct, not ambiguous
        # Check for overly casual or humorous language in safety context

        safety_keywords = ["危险", "注意", "小心", "风险", "湿滑", "能见度"]
        has_safety_content = any(kw in text for kw in safety_keywords)

        if not has_safety_content:
            return False

        # Check for excessive sarcasm or jokes in safety context
        humor_indicators = ["哈哈", "😄", "开玩笑", "逗你玩"]
        if any(indicator in text for indicator in humor_indicators):
            return True

        return False

    def _too_verbose(self, text: str) -> bool:
        """检查是否过于冗长"""
        # For driving context, responses should be concise
        # Rough heuristic: > 100 characters for Chinese text is getting long
        if len(text) > 150:
            return True

        # Check for multiple sentences (more than 2-3 is probably too much)
        sentence_breaks = text.count('。') + text.count('！') + text.count('？')
        if sentence_breaks > 3:
            return True

        return False
