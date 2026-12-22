"""Conversation Agent - LangGraph workflow for handling user queries"""
import re
from pathlib import Path
from typing import Dict, Any
from langgraph.graph import StateGraph, END
from asura.agent.state import ConversationAgentState
from asura.agent.llm import LLMClient


class ConversationAgent:
    """Conversation Agent - 处理用户查询"""

    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client
        self.persona_prompt = self._load_prompt("persona.md")
        self.conversation_prompt = self._load_prompt("conversation_agent.md")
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
        workflow = StateGraph(ConversationAgentState)

        workflow.add_node("prepare_input", self._prepare_input)
        workflow.add_node("call_llm", self._call_llm)
        workflow.add_node("parse_output", self._parse_output)

        workflow.set_entry_point("prepare_input")
        workflow.add_edge("prepare_input", "call_llm")
        workflow.add_edge("call_llm", "parse_output")
        workflow.add_edge("parse_output", END)

        return workflow.compile()

    async def process(self, state: ConversationAgentState) -> Dict[str, Any]:
        """处理用户查询并生成响应"""
        result = await self.graph.ainvoke(state)
        return result

    def _prepare_input(self, state: ConversationAgentState) -> Dict[str, Any]:
        """准备LLM输入"""
        user_message = state["user_message"]
        snapshot = state.get("snapshot")

        # Format environment data
        env_desc = ""
        if snapshot:
            env_desc = self._format_environment(snapshot)

        # Combine prompts
        system_prompt = f"{self.persona_prompt}\n\n{self.conversation_prompt}"

        user_input = f"""
# User Message

"{user_message}"

# Current Environment State

{env_desc if env_desc else "No environment data available."}

# Your Task

Understand the user's intent, determine if it's within your scope, and respond appropriately in ASURA's voice.

Follow the output format specified in your instructions.
"""

        return {
            **state,
            "persona_prompt": self.persona_prompt,
            "conversation_prompt": self.conversation_prompt,
            "llm_input": system_prompt + "\n\n" + user_input,
        }

    async def _call_llm(self, state: ConversationAgentState) -> Dict[str, Any]:
        """调用LLM生成响应"""
        system_prompt = f"{state['persona_prompt']}\n\n{state['conversation_prompt']}"

        # Extract user message from llm_input
        user_message = state["llm_input"].replace(system_prompt + "\n\n", "")

        # Check if we have conversation history
        history = state.get("conversation_history", [])

        try:
            if history:
                # Use history-aware generation
                messages = history + [{"role": "user", "content": user_message}]
                response = await self.llm.generate_with_history(system_prompt, messages)
            else:
                # Simple generation
                response = await self.llm.generate(system_prompt, user_message)

            return {**state, "llm_output": response}
        except Exception as e:
            print(f"LLM call failed: {e}")
            return {
                **state,
                "llm_output": "INTENT: error\nSCOPE: IN_SCOPE\nRESPONSE: 抱歉，系统暂时无法响应。\nDATA_USED:"
            }

    def _parse_output(self, state: ConversationAgentState) -> Dict[str, Any]:
        """解析LLM输出"""
        output = state.get("llm_output", "")

        # Parse intent
        intent = None
        intent_match = re.search(r'INTENT:\s*(.+?)(?=\n|$)', output)
        if intent_match:
            intent = intent_match.group(1).strip()

        # Parse scope
        scope = None
        scope_match = re.search(r'SCOPE:\s*(.+?)(?=\n|$)', output)
        if scope_match:
            scope = scope_match.group(1).strip()

        # Parse response
        response = ""
        response_match = re.search(r'RESPONSE:\s*\n(.+?)(?=\n\nDATA_USED:|$)', output, re.DOTALL)
        if response_match:
            response = response_match.group(1).strip()
        else:
            # Fallback: try to extract any text after RESPONSE:
            response_match = re.search(r'RESPONSE:\s*(.+?)(?=\nDATA_USED:|$)', output, re.DOTALL)
            if response_match:
                response = response_match.group(1).strip()
            else:
                # Last resort: use the whole output if no structure found
                response = output.strip()

        # Parse data used
        data_used = []
        data_match = re.search(r'DATA_USED:\s*\n(.+?)$', output, re.DOTALL)
        if data_match:
            data_text = data_match.group(1).strip()
            data_used = [line.strip('- ').strip() for line in data_text.split('\n') if line.strip()]

        return {
            **state,
            "intent": intent,
            "scope": scope,
            "response": response,
            "data_used": data_used,
        }

    def _format_environment(self, snapshot) -> str:
        """格式化环境数据为可读文本"""
        lines = [f"**Timestamp**: {snapshot.timestamp.isoformat()}"]

        if snapshot.weather:
            w = snapshot.weather
            lines.append("\n**Weather Data**:")
            if w.temperature is not None:
                lines.append(f"- Temperature: {w.temperature}°C")
            if w.apparent_temperature is not None:
                lines.append(f"- Apparent Temperature: {w.apparent_temperature}°C")
            if w.weather:
                lines.append(f"- Condition: {w.weather.value}")
            if w.precipitation_intensity is not None:
                lines.append(f"- Precipitation: {w.precipitation_intensity} mm/h")
            if w.visibility is not None:
                lines.append(f"- Visibility: {w.visibility}m")
            if w.humidity is not None:
                lines.append(f"- Humidity: {w.humidity}%")
            if w.aqi is not None:
                aqi_level = w.get_aqi_level()
                lines.append(f"- AQI: {w.aqi} ({aqi_level.value if aqi_level else 'unknown'})")
            if w.pm25 is not None:
                lines.append(f"- PM2.5: {w.pm25}")
            if w.pm10 is not None:
                lines.append(f"- PM10: {w.pm10}")

        if snapshot.astronomy:
            a = snapshot.astronomy
            lines.append("\n**Astronomy Data**:")
            lines.append(f"- Sunrise: {a.sunrise.strftime('%H:%M')}")
            lines.append(f"- Sunset: {a.sunset.strftime('%H:%M')}")
            lines.append(f"- Civil Twilight End: {a.civil_twilight_end.strftime('%H:%M')}")
            if a.minutes_to_sunset is not None:
                lines.append(f"- Minutes to sunset: {a.minutes_to_sunset:.1f}")
            if a.minutes_to_civil_twilight_end is not None:
                lines.append(f"- Minutes to twilight end: {a.minutes_to_civil_twilight_end:.1f}")
            if a.current_solar_elevation is not None:
                lines.append(f"- Solar elevation: {a.current_solar_elevation:.1f}°")

        lines.append(f"\n**Location**: {snapshot.location.latitude:.4f}, {snapshot.location.longitude:.4f}")

        return "\n".join(lines)
