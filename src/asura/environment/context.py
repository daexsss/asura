"""Environment context - maintains state and history"""
import uuid
from datetime import datetime, timedelta
from typing import Optional, List
from collections import deque

from asura.domain.models import (
    EnvironmentSnapshot,
    EnvironmentChange,
)


class EnvironmentContext:
    """环境上下文 - 维护当前和历史状态"""

    def __init__(self, max_history: int = 100):
        """
        Args:
            max_history: 保留的历史快照数量
        """
        self.current_snapshot: Optional[EnvironmentSnapshot] = None
        self.previous_snapshot: Optional[EnvironmentSnapshot] = None
        self.history: deque[EnvironmentSnapshot] = deque(maxlen=max_history)
        self.last_change: Optional[EnvironmentChange] = None

    def update(self, snapshot: EnvironmentSnapshot):
        """更新环境快照"""
        if self.current_snapshot:
            self.previous_snapshot = self.current_snapshot
            self.history.append(self.current_snapshot)

        self.current_snapshot = snapshot

        # Detect changes
        if self.previous_snapshot:
            self.last_change = self._detect_change(
                self.previous_snapshot,
                self.current_snapshot
            )

    def get_current(self) -> Optional[EnvironmentSnapshot]:
        """获取当前快照"""
        return self.current_snapshot

    def get_previous(self) -> Optional[EnvironmentSnapshot]:
        """获取上一份快照"""
        return self.previous_snapshot

    def get_history(self, minutes: int = 60) -> List[EnvironmentSnapshot]:
        """
        获取指定时间范围内的历史快照

        Args:
            minutes: 时间范围（分钟）
        """
        if not self.current_snapshot:
            return []

        cutoff = self.current_snapshot.timestamp - timedelta(minutes=minutes)
        return [
            snap for snap in self.history
            if snap.timestamp >= cutoff
        ]

    def get_last_change(self) -> Optional[EnvironmentChange]:
        """获取最近的环境变化"""
        return self.last_change

    def has_valid_data(self) -> bool:
        """是否有有效数据"""
        if not self.current_snapshot:
            return False
        return self.current_snapshot.all_data_valid

    def _detect_change(
        self,
        from_snapshot: EnvironmentSnapshot,
        to_snapshot: EnvironmentSnapshot
    ) -> EnvironmentChange:
        """检测环境变化"""
        change = EnvironmentChange(
            change_id=f"change_{uuid.uuid4().hex[:12]}",
            timestamp=to_snapshot.timestamp,
            from_snapshot=from_snapshot,
            to_snapshot=to_snapshot,
        )

        # Analyze the change
        change.analyze()

        return change
