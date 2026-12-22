"""Conversation service - main orchestrator for ASURA"""
import uuid
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any

from asura.environment.collector import EnvironmentCollector
from asura.environment.context import EnvironmentContext
from asura.events.dispatcher import EventDispatcher
from asura.agent.llm import LLMClient
from asura.agent.event_graph import EventAgent
from asura.agent.conversation_graph import ConversationAgent
from asura.agent.output_guard import OutputGuard
from asura.agent.state import EventAgentState, ConversationAgentState
from asura.domain.models import ConversationMessage, EnvironmentSnapshot
from asura.domain.enums import DataSource, AgentIntent
from asura.storage.repository import (
    EventRepository,
    ConversationRepository,
    SnapshotRepository,
)


class ConversationService:
    """对话服务 - 主要业务逻辑协调器"""

    def __init__(
        self,
        use_mock: bool = None,
        llm_client: Optional[LLMClient] = None,
    ):
        """
        初始化服务

        Args:
            use_mock: 是否使用Mock providers
            llm_client: LLM客户端（None则自动创建）
        """
        # Environment
        self.collector = EnvironmentCollector(use_mock=use_mock)
        self.context = EnvironmentContext()
        self.dispatcher = EventDispatcher(self.context)

        # Agents
        if llm_client is None:
            try:
                llm_client = LLMClient()
            except ValueError as e:
                print(f"Warning: LLM client not initialized: {e}")
                llm_client = None

        self.llm_client = llm_client
        self.event_agent = EventAgent(llm_client) if llm_client else None
        self.conversation_agent = ConversationAgent(llm_client) if llm_client else None
        self.output_guard = OutputGuard()

        # Storage
        self.event_repo = EventRepository()
        self.conversation_repo = ConversationRepository()
        self.snapshot_repo = SnapshotRepository()

    async def handle_user_message(
        self,
        session_id: str,
        text: str,
    ) -> Dict[str, Any]:
        """
        处理用户消息

        Args:
            session_id: 会话ID
            text: 用户输入文本

        Returns:
            响应字典，包含response、intent等
        """
        if not self.conversation_agent:
            return {
                "response": "系统未初始化完成，请检查LLM配置。",
                "error": "LLM client not available",
            }

        # Ensure session exists
        await self.conversation_repo.create_session(session_id)

        # Get current environment
        snapshot = self.context.get_current()
        if snapshot is None:
            # First time - collect environment
            snapshot = await self.collector.collect_snapshot()
            self.context.update(snapshot)
            await self.snapshot_repo.save_snapshot(snapshot)

        # Get conversation history
        history_records = await self.conversation_repo.get_session_messages(session_id, limit=10)
        history = [
            {"role": rec["role"], "content": rec["content"]}
            for rec in history_records
        ]

        # Save user message
        user_message = ConversationMessage(
            message_id=f"msg_{uuid.uuid4().hex[:12]}",
            session_id=session_id,
            timestamp=datetime.now(timezone.utc),
            role="user",
            content=text,
            snapshot=snapshot,
        )
        await self.conversation_repo.save_message(user_message)

        # Call conversation agent
        agent_state: ConversationAgentState = {
            "user_message": text,
            "snapshot": snapshot,
            "conversation_history": history,
            "persona_prompt": None,
            "conversation_prompt": None,
            "llm_input": None,
            "llm_output": None,
            "intent": None,
            "scope": None,
            "response": "",
            "data_used": [],
        }

        result = await self.conversation_agent.process(agent_state)

        response_text = result.get("response", "")
        intent = result.get("intent")
        scope = result.get("scope")
        data_used = result.get("data_used", [])

        # Validate output
        is_valid, warnings = self.output_guard.validate(response_text, snapshot)

        if not is_valid:
            # Use fallback for invalid response
            response_text = "抱歉，我暂时无法准确回答这个问题。"

        # Save assistant message
        assistant_message = ConversationMessage(
            message_id=f"msg_{uuid.uuid4().hex[:12]}",
            session_id=session_id,
            timestamp=datetime.now(timezone.utc),
            role="assistant",
            content=response_text,
            snapshot=snapshot,
            detected_intent=self._parse_intent(intent),
        )
        await self.conversation_repo.save_message(assistant_message)

        return {
            "response": response_text,
            "intent": intent,
            "scope": scope,
            "data_sources_used": data_used,
            "guard_warnings": warnings,
            "used_environment": snapshot is not None,
        }

    async def process_environment_update(self) -> List[Dict[str, Any]]:
        """
        处理环境更新 - 收集新环境数据，检测事件，可能触发主动发言

        Returns:
            触发的事件及其响应列表
        """
        # Collect new snapshot
        snapshot = await self.collector.collect_snapshot()
        await self.snapshot_repo.save_snapshot(snapshot)

        # Detect events
        events = self.dispatcher.process_snapshot(snapshot)

        results = []

        # Process each event with Event Agent
        for event in events:
            if not self.event_agent:
                continue

            # Call event agent
            agent_state: EventAgentState = {
                "event": event,
                "snapshot": snapshot,
                "persona_prompt": None,
                "event_prompt": None,
                "llm_input": None,
                "llm_output": None,
                "should_speak": False,
                "text": None,
                "explanation": None,
                "facts_used": [],
            }

            result = await self.event_agent.process(agent_state)

            should_speak = result.get("should_speak", False)
            text = result.get("text")
            explanation = result.get("explanation")
            facts_used = result.get("facts_used", [])

            if should_speak and text:
                # Validate output
                is_valid, warnings = self.output_guard.validate(
                    text,
                    snapshot,
                    is_safety_critical=event.priority.value in ["high", "critical"]
                )

                if is_valid:
                    # Save event with response
                    event.agent_response = text
                    await self.event_repo.save_event(event)

                    results.append({
                        "event_id": event.event_id,
                        "event_type": event.event_type.value,
                        "text": text,
                        "explanation": explanation,
                        "facts_used": facts_used,
                        "guard_warnings": warnings,
                    })
                else:
                    # Invalid response - don't speak
                    event.agent_response = None
                    await self.event_repo.save_event(event)
            else:
                # Agent decided not to speak
                await self.event_repo.save_event(event)

        return results

    async def get_current_environment(self) -> Optional[Dict[str, Any]]:
        """获取当前环境状态"""
        snapshot = self.context.get_current()

        if snapshot is None:
            # Collect fresh data
            snapshot = await self.collector.collect_snapshot()
            self.context.update(snapshot)
            await self.snapshot_repo.save_snapshot(snapshot)

        return self._format_snapshot_dict(snapshot)

    async def refresh_environment(self) -> Dict[str, Any]:
        """强制刷新环境数据"""
        snapshot = await self.collector.collect_snapshot()
        self.context.update(snapshot)
        await self.snapshot_repo.save_snapshot(snapshot)
        return self._format_snapshot_dict(snapshot)

    def _format_snapshot_dict(self, snapshot: EnvironmentSnapshot) -> Dict[str, Any]:
        """格式化快照为字典"""
        result = {
            "snapshot_id": snapshot.snapshot_id,
            "timestamp": snapshot.timestamp.isoformat(),
            "location": {
                "latitude": snapshot.location.latitude,
                "longitude": snapshot.location.longitude,
            },
        }

        if snapshot.weather:
            w = snapshot.weather
            result["weather"] = {
                "temperature": w.temperature,
                "weather": w.weather.value if w.weather else None,
                "precipitation_intensity": w.precipitation_intensity,
                "visibility": w.visibility,
                "aqi": w.aqi,
                "pm25": w.pm25,
                "pm10": w.pm10,
                "source": w.source.value,
            }

        if snapshot.astronomy:
            a = snapshot.astronomy
            result["astronomy"] = {
                "sunrise": a.sunrise.isoformat(),
                "sunset": a.sunset.isoformat(),
                "civil_twilight_end": a.civil_twilight_end.isoformat(),
                "minutes_to_sunset": a.minutes_to_sunset,
                "minutes_to_twilight_end": a.minutes_to_civil_twilight_end,
            }

        return result

    def _parse_intent(self, intent_str: Optional[str]) -> Optional[AgentIntent]:
        """解析意图字符串"""
        if not intent_str:
            return None

        intent_map = {
            "weather": AgentIntent.WEATHER_QUERY,
            "temperature": AgentIntent.TEMPERATURE_QUERY,
            "sunset": AgentIntent.SUNSET_QUERY,
            "visibility": AgentIntent.VISIBILITY_QUERY,
            "aqi": AgentIntent.AQI_QUERY,
            "environment": AgentIntent.ENVIRONMENT_QUERY,
            "out_of_scope": AgentIntent.OUT_OF_SCOPE,
            "emotion": AgentIntent.EMOTION_EXPRESSION,
            "capability": AgentIntent.CAPABILITY_QUESTION,
            "challenge": AgentIntent.CHALLENGE,
            "chat": AgentIntent.GENERAL_CHAT,
        }

        for key, value in intent_map.items():
            if key in intent_str.lower():
                return value

        return None
