"""LLM client wrapper for OpenAI-compatible APIs"""
from typing import Optional, List, Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from asura.config.settings import settings


class LLMClient:
    """LLM客户端包装器"""

    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
    ):
        self.base_url = base_url or settings.llm_base_url
        self.api_key = api_key or settings.llm_api_key
        self.model = model or settings.llm_model
        self.temperature = temperature if temperature is not None else settings.llm_temperature

        if not self.api_key:
            raise ValueError("LLM API key is required")

        self.client = ChatOpenAI(
            base_url=self.base_url,
            api_key=self.api_key,
            model=self.model,
            temperature=self.temperature,
        )

    async def generate(
        self,
        system_prompt: str,
        user_message: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        生成响应

        Args:
            system_prompt: 系统提示
            user_message: 用户消息
            context: 额外上下文
        """
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_message),
        ]

        try:
            response = await self.client.ainvoke(messages)
            return response.content
        except Exception as e:
            raise Exception(f"LLM generation failed: {e}")

    async def generate_with_history(
        self,
        system_prompt: str,
        messages: List[Dict[str, str]],
    ) -> str:
        """
        带历史的生成

        Args:
            system_prompt: 系统提示
            messages: 消息历史 [{"role": "user"|"assistant", "content": "..."}]
        """
        langchain_messages = [SystemMessage(content=system_prompt)]

        for msg in messages:
            if msg["role"] == "user":
                langchain_messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                langchain_messages.append(AIMessage(content=msg["content"]))

        try:
            response = await self.client.ainvoke(langchain_messages)
            return response.content
        except Exception as e:
            raise Exception(f"LLM generation failed: {e}")
