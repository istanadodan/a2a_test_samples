# ============================================
# agents/weather_agent/agent.py - Agent 1: 날씨 에이전트 (OpenAI)
# ============================================

import os
import httpx
from openai import OpenAI
from common.a2a_base import A2AAgent, AgentCard, MCPTool, Message, Part
from typing import List, Dict, Any
import uuid
from contextlib import AsyncExitStack
from fastmcp import Client
from mcp import types
from langchain.tools import StructuredTool
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from fastmcp.client.client import CallToolResult
import logging

mcp_server_path = (
    r"D:\works\ai-projects\agentic-a2a-proj\agents\weather_agent\mcp_server.py"
)

logger = logging.getLogger(__name__)


class WeatherAgent(A2AAgent):
    """날씨 정보 제공 에이전트 - OpenAI GPT-4 사용"""

    def __init__(self):
        super().__init__(
            name="WeatherAgent",
            version="1.0.0",
            description="날씨 정보를 제공하는 에이전트",
            port=8001,
        )
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            from dotenv import load_dotenv

            load_dotenv()
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("OPENAI_API_KEY environment variable is not set")

        self.llm: ChatOpenAI = ChatOpenAI(
            model=os.getenv("OPENAI_MODEL", ""), temperature=0.7
        )
        self.exit_stack = AsyncExitStack()
        self.mcp_client = Client(transport=mcp_server_path)
        self.mcp_initialized = False

        print(f"✅ WeatherAgent initialized on port {self.port}")

    # 비동기 연결 처리
    async def initialize(self):
        self.session = await self.exit_stack.enter_async_context(self.mcp_client)
        self.mcp_tools: list[types.Tool] = await self.mcp_client.list_tools()
        self.mcp_initialized = True
        logger.info(f"mcp tools: \n{self.mcp_tools}")

    async def get_agent_card(self) -> AgentCard:
        return AgentCard(
            name=self.name,
            version=self.version,
            description=self.description,
            url=f"http://localhost:{self.port}",
            skills=[
                {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.args_schema,
                }
                for tool in await self.get_mcp_tools()
            ],
        )

    def _get_transfer_func(self, mcp_func_nm):
        async def func(**param):
            # mcp 서버 호출
            result = await self.mcp_client.call_tool(mcp_func_nm, arguments=param)
            logger.info(f"result={result}")
            # 후처리
            if not isinstance(result, CallToolResult):
                if isinstance(result, dict):
                    return str(result)
                return str(result)

            # CallToolResult
            if isinstance(result.content, list) and len(result.content) > 0:
                # content가 리스트인 경우 (여러 ContentBlock)
                return "\n".join(
                    str(getattr(c, "text", "") if hasattr(c, "text") else c)
                    for c in result.content
                )

        return func

    async def get_mcp_tools(self) -> list[StructuredTool]:
        if self.mcp_initialized is False:
            await self.initialize()

        return [
            StructuredTool.from_function(
                coroutine=self._get_transfer_func(tool.name),
                name=tool.name,
                description=tool.description,
                args_schema=tool.inputSchema,
            )
            for tool in await self.mcp_client.list_tools()
        ]

    async def process_task(self, message: Message) -> List[Message]:
        """날씨 앱 MCP을 호출한다."""
        # task_data = {
        #     "skill": agent_name,
        #     "parameter": msg_anz_rst.payload,
        #     "user": user_message,
        # }
        import json

        user_text = next((p.text for p in message.parts if p.kind == "text"), "") or ""
        logger.info(f"input: {message}\nuser_text: {user_text}")
        task_data = json.loads(user_text)

        if self.mcp_initialized is False:
            await self.initialize()

        answer = await self.mcp_client.call_tool(
            name=task_data["skill"], arguments=task_data["parameter"]
        )

        logger.info(f"mcp_answer: {answer}")

        return [
            Message(
                role="agent",
                parts=[Part(kind="text", text=str(answer))],
                message_id=str(uuid.uuid4()),
            )
        ]

    async def process_task2(self, message: Message) -> List[Message]:
        """날씨 앱 MCP을 호출한다."""

        """
        mcp client:
        1. MCP CLient 생성 및 서버연결
        * init
            * connect to server
            * initialize
            * list_tools()호출 -> self.tools생성
        2. MCP tools목록 작성 및 연동
            * agent에서 필요시 생성한다
        3. LLM pipeline - agent연동

        'client생성하고 query를 통해 질의한다'
        - llm을 주입받음
        - query -> prompt로 변환
        - 

        """
        # mcp 연결생성
        # mcp 목록취득
        # llm에 mcp바인딩 프롬프트
        # llm결과 parse
        # 결과 Message로 변환해 반환

        """OpenAI를 사용해 작업 처리"""
        user_text = next((p.text for p in message.parts if p.kind == "text"), "") or ""
        logger.info(f"input: {message}\nuser_text: {user_text}")
        # OpenAI로 응답 생성
        template = ChatPromptTemplate.from_messages(
            [
                ("system", "사용자가 날씨에 관해 질의하면 툴을 사용해서 답변하세요"),
                ("human", "{query}"),
                MessagesPlaceholder(variable_name="agent_scratchpad"),
            ],
        )
        # mcp tool
        tools = await self.get_mcp_tools()
        # agent 호출
        agent = create_tool_calling_agent(llm=self.llm, tools=tools, prompt=template)
        agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)
        logger.info(f"agent_executor: {agent_executor.get_prompts()}")

        answer = dict(output="맑음") or await agent_executor.ainvoke(
            {"query": user_text}
        )
        logger.info(f"answer: {answer}")

        return [
            Message(
                role="agent",
                parts=[Part(kind="text", text=answer["output"])],
                message_id=str(uuid.uuid4()),
            )
        ]


if __name__ == "__main__":
    weather_agent = WeatherAgent()
    weather_agent.run()
