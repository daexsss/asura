"""Event Agent - LangGraph workflow for proactive environment communication"""
import re
from pathlib import Path
from typing import Dict, Any
from langgraph.graph import StateGraph, END
from asura.agent.state import EventAgentState
from asura.agent.llm import LLMClient
from asura.domain.enums import EventAction


class EventAgent:
    """Event Agent - 处理环境事件的主动发言"""

    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client
        self.persona_prompt = self._load_prompt("persona.md")
        self.event_prompt = self._load_prompt("event_agent.md")
        self.graph = self._build_graph()

    def _load_prompt(self, filename: str) -> str:
        """加载提示模板"""
        prompt_path = Path(__file__).parent / "prompts" / filename
        try:
            with open(prompt_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            print(f"Warning: Could not load prompt {filename}: {e}")
            return ""

    def _build_graph(self) -> StateGraph:
        """构建LangGraph工作流"""
        workflow = StateGraph(EventAgentState)

        workflow.add_node("prepare_input", self._prepare_input)
        workflow.add_node("call_llm", self._call_llm)
        workflow.add_node("parse_output", self._parse_output)

        workflow.set_entry_point("prepare_input")
        workflow.add_edge("prepare_input", "call_llm")
        workflow.add_edge("call_llm", "parse_output")
        workflow.add_edge("parse_output", END)

        return workflow.compile()

    async def process(self, state: EventAgentState) -> Dict[str, Any]:
        """处理事件并生成响应"""
        result = await self.graph.ainvoke(state)
        return result

    def _prepare_input(self, state: EventAgentState) -> Dict[str, Any]:
        """准备LLM输入"""
        event = state["event"]
        snapshot = state["snapshot"]

        # Format environment data
        env_desc = self._format_environment(snapshot)

        # Format event data
        event_desc = self._format_event(event)

        # Combine prompts
        system_prompt = f"{self.persona_prompt}\n\n{self.event_prompt}"

        user_message = f"""
# Environment Event Detected

{event_desc}

# Current Environment State

{env_desc}

# Your Task

Decide whether this event warrants proactive communication to the driver, and if so, craft an appropriate message in ASURA's voice.

Follow the output format specified in your instructions.
"""

        return {
            **state,
            "persona_prompt": self.persona_prompt,
            "event_prompt": self.event_prompt,
            "llm_input": system_prompt + "\n\n" + user_message,
        }

    async def _call_llm(self, state: EventAgentState) -> Dict[str, Any]:
        """调用LLM生成响应"""
        system_prompt = f"{state['persona_prompt']}\n\n{state['event_prompt']}"

        # Extract user message from llm_input
        user_message = state["llm_input"].replace(system_prompt + "\n\n", "")

        try:
            response = await self.llm.generate(system_prompt, user_message)
            return {**state, "llm_output": response}
        except Exception as e:
            print(f"LLM call failed: {e}")
            return {
                **state,
                "llm_output": "DECISION: SILENT\nREASONING: LLM error\nMESSAGE:\nFACTS_USED:"
            }

    def _parse_output(self, state: EventAgentState) -> Dict[str, Any]:
        """解析LLM输出"""
        output = state.get("llm_output", "")

        # Parse decision
        should_speak = False
        decision_match = re.search(r'DECISION:\s*(SPEAK|SILENT)', output, re.IGNORECASE)
        if decision_match:
            should_speak = decision_match.group(1).upper() == "SPEAK"

        # Parse message
        text = None
        message_match = re.search(r'MESSAGE:\s*\n(.+?)(?=\n\n|\nFACTS_USED:|$)', output, re.DOTALL)
        if message_match and should_speak:
            text = message_match.group(1).strip()

        # Parse reasoning
        explanation = None
        reasoning_match = re.search(r'REASONING:\s*\n(.+?)(?=\n\n|MESSAGE:|$)', output, re.DOTALL)
        if reasoning_match:
            explanation = reasoning_match.group(1).strip()

        # Parse facts used
        facts_used = []
        facts_match = re.search(r'FACTS_USED:\s*\n(.+?)$', output, re.DOTALL)
        if facts_match:
            facts_text = facts_match.group(1).strip()
            facts_used = [line.strip('- ').strip() for line in facts_text.split('\n') if line.strip()]

        return {
            **state,
            "should_speak": should_speak,
            "text": text,
            "explanation": explanation,
            "facts_used": facts_used,
        }

    def _format_environment(self, snapshot) -> str:
        """格式化环境数据为可读文本"""
        lines = [f"**Timestamp**: {snapshot.timestamp.isoformat()}"]

        if snapshot.weather:
            w = snapshot.weather
            lines.append("\n**Weather Data**:")
            if w.temperature is not None:
                lines.append(f"- Temperature: {w.temperature}°C")
            if w.weather:
                lines.append(f"- Condition: {w.weather.value}")
            if w.precipitation_intensity is not None:
                lines.append(f"- Precipitation: {w.precipitation_intensity} mm/h")
            if w.visibility is not None:
                lines.append(f"- Visibility: {w.visibility}m")
            if w.aqi is not None:
                lines.append(f"- AQI: {w.aqi}")
            if w.pm25 is not None:
                lines.append(f"- PM2.5: {w.pm25}")

        if snapshot.astronomy:
            a = snapshot.astronomy
            lines.append("\n**Astronomy Data**:")
            lines.append(f"- Sunrise: {a.sunrise.strftime('%H:%M')}")
            lines.append(f"- Sunset: {a.sunset.strftime('%H:%M')}")
            if a.minutes_to_sunset is not None:
                lines.append(f"- Minutes to sunset: {a.minutes_to_sunset:.1f}")
            if a.minutes_to_civil_twilight_end is not None:
                lines.append(f"- Minutes to twilight end: {a.minutes_to_civil_twilight_end:.1f}")

        return "\n".join(lines)

    def _format_event(self, event) -> str:
        """格式化事件数据"""
        lines = [
            f"**Event Type**: {event.event_type.value}",
            f"**Priority**: {event.priority.value}",
            f"**Timestamp**: {event.timestamp.isoformat()}",
            "\n**Event Facts**:"
        ]

        for key, value in event.facts.items():
            lines.append(f"- {key}: {value}")

        return "\n".join(lines)
