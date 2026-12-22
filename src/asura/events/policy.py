"""Event intervention policy - decides whether to trigger agent"""
from datetime import datetime, timedelta
from typing import List, Optional
from collections import deque

from asura.domain.models import EnvironmentEvent
from asura.domain.enums import EventAction, EventPriority
from asura.events.rules import EventRules
from asura.events.cooldown import CooldownManager


class InterventionPolicy:
    """事件干预策略 - 决定是否触发Agent"""

    def __init__(self, rules: EventRules, cooldown_manager: CooldownManager):
        self.rules = rules
        self.cooldown_manager = cooldown_manager
        # Track recent interventions for rate limiting
        self.recent_interventions: deque = deque(maxlen=100)

    def should_intervene(self, events: List[EnvironmentEvent]) -> List[EnvironmentEvent]:
        """
        决定哪些事件应该触发Agent

        返回: 应该处理的事件列表（带action标记）
        """
        if not events:
            return []

        # Filter and prioritize events
        valid_events = []

        for event in events:
            # Check data freshness
            if not self._is_data_fresh(event):
                event.action_taken = EventAction.IGNORE
                continue

            # Check cooldown
            if not self.cooldown_manager.is_cooled_down(event):
                event.action_taken = EventAction.IGNORE
                continue

            # Check duplicate
            if self.cooldown_manager.is_duplicate(event):
                event.action_taken = EventAction.IGNORE
                continue

            # Event is valid
            valid_events.append(event)

        if not valid_events:
            return []

        # Check rate limiting
        max_per_minute = self.rules.get_global_config("max_events_per_minute", 2)
        if not self._within_rate_limit(max_per_minute):
            # Queue lower priority events
            valid_events = self._apply_rate_limiting(valid_events, max_per_minute)

        # Merge similar events if configured
        if self.rules.get_global_config("multi_event_merging", True):
            valid_events = self._merge_similar_events(valid_events)

        # Assign actions
        for event in valid_events:
            if event.action_taken is None:
                event.action_taken = EventAction.SAY

        return valid_events

    def record_intervention(self, event: EnvironmentEvent):
        """记录干预发生"""
        self.recent_interventions.append({
            "event_id": event.event_id,
            "event_type": event.event_type,
            "timestamp": event.timestamp,
        })
        self.cooldown_manager.mark_fired(event)

    def _is_data_fresh(self, event: EnvironmentEvent) -> bool:
        """检查数据是否新鲜"""
        snapshot = event.snapshot

        # Check if snapshot has stale data
        if snapshot.has_stale_data:
            return False

        # Check data age
        staleness_seconds = self.rules.get_global_config("data_staleness_seconds", 900)
        if snapshot.weather and snapshot.weather.age_seconds > staleness_seconds:
            return False

        return True

    def _within_rate_limit(self, max_per_minute: int) -> bool:
        """检查是否在速率限制内"""
        now = datetime.now()
        cutoff = now - timedelta(minutes=1)

        recent_count = sum(
            1 for item in self.recent_interventions
            if item["timestamp"] >= cutoff
        )

        return recent_count < max_per_minute

    def _apply_rate_limiting(
        self,
        events: List[EnvironmentEvent],
        max_allowed: int
    ) -> List[EnvironmentEvent]:
        """应用速率限制 - 保留高优先级事件"""
        # Sort by priority
        priority_order = {
            EventPriority.CRITICAL: 0,
            EventPriority.HIGH: 1,
            EventPriority.MEDIUM: 2,
            EventPriority.LOW: 3,
        }

        sorted_events = sorted(events, key=lambda e: priority_order.get(e.priority, 99))

        # Take top N based on current capacity
        now = datetime.now()
        cutoff = now - timedelta(minutes=1)
        recent_count = sum(
            1 for item in self.recent_interventions
            if item["timestamp"] >= cutoff
        )

        capacity = max(0, max_allowed - recent_count)

        result = []
        for i, event in enumerate(sorted_events):
            if i < capacity:
                event.action_taken = EventAction.SAY
                result.append(event)
            else:
                event.action_taken = EventAction.QUEUE
                result.append(event)

        return result

    def _merge_similar_events(
        self,
        events: List[EnvironmentEvent]
    ) -> List[EnvironmentEvent]:
        """合并相似事件"""
        if len(events) <= 1:
            return events

        # For now, simple merging: if multiple events from same snapshot,
        # prioritize by importance

        # Group by snapshot
        from collections import defaultdict
        by_snapshot = defaultdict(list)

        for event in events:
            by_snapshot[event.snapshot.snapshot_id].append(event)

        # Keep highest priority event from each snapshot
        result = []
        for snapshot_events in by_snapshot.values():
            if len(snapshot_events) == 1:
                result.extend(snapshot_events)
            else:
                # Sort by priority and keep top one
                priority_order = {
                    EventPriority.CRITICAL: 0,
                    EventPriority.HIGH: 1,
                    EventPriority.MEDIUM: 2,
                    EventPriority.LOW: 3,
                }
                sorted_events = sorted(
                    snapshot_events,
                    key=lambda e: priority_order.get(e.priority, 99)
                )
                # Keep only the highest priority, but store others in facts
                primary = sorted_events[0]
                if len(sorted_events) > 1:
                    primary.facts["merged_events"] = [
                        {
                            "event_type": e.event_type.value,
                            "facts": e.facts
                        }
                        for e in sorted_events[1:]
                    ]
                result.append(primary)

        return result
