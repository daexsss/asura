"""Data repository for database operations"""
import json
from datetime import datetime
from typing import Optional, List
import aiosqlite
from asura.domain.models import (
    EnvironmentEvent,
    ConversationMessage,
    EnvironmentSnapshot,
)
from asura.storage.database import get_database


class EventRepository:
    """事件数据仓库"""

    async def save_event(self, event: EnvironmentEvent):
        """保存事件"""
        db = await get_database()
        try:
            await db.execute("""
                INSERT INTO events (
                    event_id, event_type, priority, timestamp, snapshot_id,
                    facts, action_taken, agent_response, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                event.event_id,
                event.event_type.value,
                event.priority.value,
                event.timestamp.isoformat(),
                event.snapshot.snapshot_id if event.snapshot else None,
                json.dumps(event.facts),
                event.action_taken.value if event.action_taken else None,
                event.agent_response,
                datetime.now().isoformat(),
            ))
            await db.commit()
        finally:
            await db.close()

    async def get_recent_events(self, limit: int = 10) -> List[dict]:
        """获取最近的事件"""
        db = await get_database()
        try:
            cursor = await db.execute("""
                SELECT event_id, event_type, priority, timestamp, action_taken, agent_response
                FROM events
                ORDER BY timestamp DESC
                LIMIT ?
            """, (limit,))
            rows = await cursor.fetchall()
            return [
                {
                    "event_id": row[0],
                    "event_type": row[1],
                    "priority": row[2],
                    "timestamp": row[3],
                    "action_taken": row[4],
                    "agent_response": row[5],
                }
                for row in rows
            ]
        finally:
            await db.close()


class ConversationRepository:
    """对话数据仓库"""

    async def create_session(self, session_id: str):
        """创建会话"""
        db = await get_database()
        try:
            now = datetime.now().isoformat()
            await db.execute("""
                INSERT OR IGNORE INTO conversation_sessions (session_id, created_at, updated_at, metadata)
                VALUES (?, ?, ?, ?)
            """, (session_id, now, now, "{}"))
            await db.commit()
        finally:
            await db.close()

    async def save_message(self, message: ConversationMessage):
        """保存消息"""
        db = await get_database()
        try:
            await db.execute("""
                INSERT INTO conversation_messages (
                    message_id, session_id, timestamp, role, content, intent,
                    snapshot_id, data_sources
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                message.message_id,
                message.session_id,
                message.timestamp.isoformat(),
                message.role,
                message.content,
                message.detected_intent.value if message.detected_intent else None,
                message.snapshot.snapshot_id if message.snapshot else None,
                json.dumps([ds.value for ds in message.data_sources_used]),
            ))

            # Update session timestamp
            await db.execute("""
                UPDATE conversation_sessions
                SET updated_at = ?
                WHERE session_id = ?
            """, (datetime.now().isoformat(), message.session_id))

            await db.commit()
        finally:
            await db.close()

    async def get_session_messages(self, session_id: str, limit: int = 20) -> List[dict]:
        """获取会话消息"""
        db = await get_database()
        try:
            cursor = await db.execute("""
                SELECT message_id, timestamp, role, content, intent
                FROM conversation_messages
                WHERE session_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
            """, (session_id, limit))
            rows = await cursor.fetchall()
            return [
                {
                    "message_id": row[0],
                    "timestamp": row[1],
                    "role": row[2],
                    "content": row[3],
                    "intent": row[4],
                }
                for row in reversed(rows)  # Return in chronological order
            ]
        finally:
            await db.close()


class SnapshotRepository:
    """快照数据仓库"""

    async def save_snapshot(self, snapshot: EnvironmentSnapshot):
        """保存快照"""
        db = await get_database()
        try:
            await db.execute("""
                INSERT OR REPLACE INTO environment_snapshots (
                    snapshot_id, timestamp, data, created_at
                ) VALUES (?, ?, ?, ?)
            """, (
                snapshot.snapshot_id,
                snapshot.timestamp.isoformat(),
                snapshot.model_dump_json(),
                datetime.now().isoformat(),
            ))
            await db.commit()
        finally:
            await db.close()
