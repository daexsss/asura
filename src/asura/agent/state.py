"""Agent state definitions for LangGraph"""
from typing import TypedDict, Optional, List, Dict, Any
from asura.domain.models import EnvironmentSnapshot, EnvironmentEvent


class EventAgentState(TypedDict):
    """Event Agent state"""
    # Input
    event: EnvironmentEvent
    snapshot: EnvironmentSnapshot

    # Processing
    persona_prompt: Optional[str]
    event_prompt: Optional[str]
    llm_input: Optional[str]
    llm_output: Optional[str]

    # Output
    should_speak: bool
    text: Optional[str]
    explanation: Optional[str]
    facts_used: List[str]


class ConversationAgentState(TypedDict):
    """Conversation Agent state"""
    # Input
    user_message: str
    snapshot: Optional[EnvironmentSnapshot]
    conversation_history: List[Dict[str, str]]

    # Processing
    persona_prompt: Optional[str]
    conversation_prompt: Optional[str]
    llm_input: Optional[str]
    llm_output: Optional[str]

    # Output
    intent: Optional[str]
    scope: Optional[str]
    response: str
    data_used: List[str]
