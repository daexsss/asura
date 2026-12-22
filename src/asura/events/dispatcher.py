"""Event dispatcher - orchestrates event detection and processing"""
from typing import List, Optional
import logging

from asura.domain.models import (
    EnvironmentSnapshot,
    EnvironmentChange,
    EnvironmentEvent,
)
from asura.domain.enums import EventAction
from asura.events.rules import EventRules
from asura.events.detectors import EventDetector
from asura.events.cooldown import CooldownManager
from asura.events.policy import InterventionPolicy
from asura.environment.context import EnvironmentContext

logger = logging.getLogger(__name__)


class EventDispatcher:
    """事件调度器 - 协调事件检测和处理流程"""

    def __init__(self, context: EnvironmentContext):
        self.context = context
        self.rules = EventRules()
        self.detector = EventDetector(self.rules)
        self.cooldown_manager = CooldownManager(self.rules)
        self.policy = InterventionPolicy(self.rules, self.cooldown_manager)

    def process_snapshot(self, snapshot: EnvironmentSnapshot) -> List[EnvironmentEvent]:
        """
        处理新的环境快照，检测并决定事件

        返回: 应该触发Agent的事件列表
        """
        # Update context
        self.context.update(snapshot)

        # Get previous snapshot and change
        previous = self.context.get_previous()
        change = self.context.get_last_change()

        # Detect all potential events
        detected_events = self.detector.detect_all(snapshot, previous, change)

        if not detected_events:
            logger.debug("No events detected")
            return []

        logger.info(f"Detected {len(detected_events)} potential events")

        # Apply intervention policy
        approved_events = self.policy.should_intervene(detected_events)

        if not approved_events:
            logger.debug("No events approved by policy")
            return []

        # Filter for SAY actions (should trigger agent)
        events_to_process = [
            event for event in approved_events
            if event.action_taken == EventAction.SAY
        ]

        logger.info(f"Approved {len(events_to_process)} events for processing")

        # Record interventions
        for event in events_to_process:
            self.policy.record_intervention(event)

        return events_to_process

    def get_pending_events(self) -> List[EnvironmentEvent]:
        """获取待处理的队列事件（暂未实现完整队列）"""
        # TODO: Implement event queue if needed
        return []
