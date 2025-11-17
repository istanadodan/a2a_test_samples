# ============================================
# orchestrator.py - A2A 오케스트레이터 (메인 실행)
# ============================================

import asyncio
import httpx
from typing import List, Dict, Any, cast
from common.a2a_base import A2AAgent, AgentCard
import uuid
import os
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.runnables import RunnablePassthrough, Runnable
from utils.llm_openai import get_openai_client
from common.models import IntentResult
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class A2AOrchestrator:
    """여러 A2A 에이전트를 조율하는 오케스트레이터"""

    def __init__(self):
        self.agents: Dict[str, str] = {
            "weather": "http://localhost:8001",
            "translate": "http://localhost:8002",
            "summary": "http://localhost:8003",
        }
        self.agent_cards: Dict[str, AgentCard] = {}

    async def discover_all_agents(self) -> Dict[str, AgentCard]:
        discovered = {}
        for name, url in self.agents.items():
            try:
                card = await self.discover_agent(url)
                discovered[name] = card
                self.agent_cards[name] = card
                logger.info(f"✓발견: {card.name}: {card.description}")
            except Exception as e:
                logger.info(f"x 실패: {name} = {str(e)}")
        return discovered

    async def discover_agent(self, agent_url: str) -> AgentCard:
        """에이전트 카드 가져오기"""
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{agent_url}/.well-known/agent.json")
            data = response.json()
            return AgentCard(**data)

    # message: user query + payload
    async def send_task_to_agent(self, agent_url: str, message: str) -> Dict[str, Any]:
        """에이전트에게 작업 전송"""
        payload = {
            "jsonrpc": "2.0",
            "id": str(uuid.uuid4()),
            "method": "tasks/send",
            "params": {
                "message": {
                    "role": "user",
                    "parts": [{"kind": "text", "text": message}],
                    "messageId": str(uuid.uuid4()),
                }
            },
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(agent_url, json=payload)
            return response.json()

    async def find_agent_by_capability(self, skill_name: str) -> tuple:
        """해당 기능을 수행할 수 있는 에이전트 찾기"""
        for name, card in self.agent_cards.items():
            for skill in card.skills:
                if skill["name"] == skill_name:
                    return name, skill_name
        return ()

    async def intent_analyze(self, user_message: str) -> IntentResult:
        """의도 분석"""
        # 간단한 의도 분석 로직 (실제 구현 필요)
        # 서비스생성
        llm = get_openai_client()
        output_parser = PydanticOutputParser(pydantic_object=IntentResult)
        prompt_template = PromptTemplate.from_template(
            """
당신의 임무는 자연어 요청을 분석하여 A2A 메시지로 변환하는 것입니다. 
아래 skills 정보를 참고해 이 중 어떤 skill이 사용자 요청을 처리하는데 적절한지 선택하시오.

[skills]
{skills}

출력 형식은 반드시 다음 JSON 스키마를 따릅니다:
{format_instructions}

규칙:
1. skills 기능 설명을 기반으로 가장 적합한 skill을 선택할 것.
2. 사용자 요청의 목적을 짧은 구로 요약해 intent로 기록할 것.
3. 필요한 데이터는 payload에 key-value 형태로 정리할 것.
4. 스키마에 없는 필드는 포함하지 않을 것.
5. 과정 설명이나 이유는 출력하지 않을 것.

사용자 요청:
{message}
"""
        )
        chain = (
            RunnablePassthrough.assign(
                skills=lambda _: "\n".join(
                    [
                        f"skill name: {skill['name']}:\n - 기능내용: {skill['description']}\n - 파라미터: {skill['parameters']}"
                        for card in self.agent_cards.values()
                        for skill in card.skills
                    ]
                ),
                format_instructions=lambda _: output_parser.get_format_instructions(),
            )
            | prompt_template
            | llm
            | output_parser
        )

        # agent 호출처리
        return await cast(Runnable, chain).ainvoke(input={"message": user_message})

    async def process_user_input(self, user_message: str) -> dict:
        """자연어 입력을 처리하는 핵심 메시드
        1. 의도분석
        2. 적절한 에이전트 찾기
        3. 파라미터 추출
        4. 태스크 실행
        """
        # 1. 의도분석
        msg_anz_rst: IntentResult = await self.intent_analyze(user_message)
        logger.info(f"질의분석 결과: {msg_anz_rst}")

        if not (msg_anz_rst or msg_anz_rst.target_agent):
            raise ValueError("입력을 이해할 수 없습니다. 다시 시도해 주세요")

        # 2. 에이전트 찾기
        agent_name, skill_name = await self.find_agent_by_capability(msg_anz_rst.skill)
        if not agent_name:
            raise ValueError(
                f"'{msg_anz_rst.intent}' 기능을 수행할 수 있는 에이전트를 찾을 수 없습니다."
            )

        # 3. 태스크 데이터 구성
        task_data = {
            "skill": skill_name,
            "parameter": msg_anz_rst.payload,
            "user": user_message,
        }
        logger.info(f"감지된 agent명: {agent_name}, params: {task_data}")

        # 4. 태스크 실행
        result = await self.execute_task(agent_name, task_data)
        return {
            "agent": agent_name,
            "intent": msg_anz_rst.intent,
            "params": "params",
            "timestamp": datetime.now().isoformat(),  # 실제 시간 사용
            "status": "success",
            "result": result,
        }

    async def execute_task(self, agent_name: str, task_data: dict) -> dict:
        """특정 에이전트에게 작업 실행 요청"""
        if agent_name not in self.agents:
            raise ValueError(f"등록되지 않은 에이전트: {agent_name}")
        import json

        agent_url = self.agents[agent_name] + "/execute"
        return await self.send_task_to_agent(agent_url, json.dumps(task_data))

    # async def run_demo(self):
    #     """데모 시나리오 실행"""
    #     logger.info("\n" + "=" * 60)
    #     logger.info("🤖 A2A Multi-Agent Demo Started")
    #     logger.info("=" * 60 + "\n")

    #     # 1. 모든 에이전트 발견
    #     logger.info("📋 Step 1: Agent Discovery")
    #     for name, url in self.agents.items():
    #         card = await self.discover_agent(url)
    #         logger.info(f"  ✓ {card.name}: {card.description}")

    #     logger.info("\n" + "-" * 60 + "\n")

    #     # 2. WeatherAgent 테스트 (OpenAI)
    #     logger.info("🌤️  Step 2: Testing WeatherAgent (OpenAI GPT-4)")
    #     result = await self.send_task_to_agent(
    #         self.agents["weather"], "서울 날씨가 어때?"
    #     )
    #     logger.info(
    #         f"  Response: {result['result']['messages'][-1]['parts'][0]['text'][:100]}..."
    #     )

    #     logger.info("\n" + "-" * 60 + "\n")

    #     # 3. TranslateAgent 테스트 (Claude)
    #     logger.info("🌐 Step 3: Testing TranslateAgent (Claude Sonnet)")
    #     result = await self.send_task_to_agent(
    #         self.agents["translate"], "안녕하세요. 저는 AI 에이전트입니다."
    #     )
    #     logger.info(
    #         f"  Response: {result['result']['messages'][-1]['parts'][0]['text'][:100]}..."
    #     )

    #     logger.info("\n" + "-" * 60 + "\n")

    #     # 4. SummaryAgent 테스트 (Gemini)
    #     logger.info("📝 Step 4: Testing SummaryAgent (Gemini)")
    #     long_text = """
    #     Agent-to-Agent (A2A) 프로토콜은 Google이 개발한 AI 에이전트 간 통신을 위한
    #     오픈 표준입니다. 이 프로토콜은 서로 다른 프레임워크와 벤더로 만들어진
    #     에이전트들이 효과적으로 소통하고 협업할 수 있도록 합니다. HTTP와 JSON-RPC 2.0을
    #     기반으로 하며, 스트리밍과 비동기 처리를 지원합니다. MCP와 함께 사용하면
    #     에이전트가 도구를 사용하면서 동시에 다른 에이전트와 협력할 수 있습니다.
    #     """
    #     result = await self.send_task_to_agent(self.agents["summary"], long_text)
    #     logger.info(
    #         f"  Response: {result['result']['messages'][-1]['parts'][0]['text'][:200]}..."
    #     )

    #     logger.info("\n" + "=" * 60)
    #     logger.info("✅ A2A Multi-Agent Demo Completed Successfully!")
    #     logger.info("=" * 60 + "\n")


async def main():
    """메인 실행 함수"""
    # 환경 변수 확인
    required_vars = ["OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GOOGLE_API_KEY"]
    missing = [v for v in required_vars if not os.getenv(v)]
    if missing:
        logger.info(f"❌ Missing environment variables: {', '.join(missing)}")
        logger.info("Please set them in .env file")
        return

    logger.info("🚀 Starting A2A Multi-Agent System...\n")

    # 각 에이전트를 별도 프로세스로 실행 (실제로는 별도 터미널에서 실행해야 함)
    logger.info("⚠️  Please run each agent in separate terminals:")
    logger.info("   Terminal 1: python -m agents.weather_agent.agent")
    logger.info("   Terminal 2: python -m agents.translate_agent.agent")
    logger.info("   Terminal 3: python -m agents.summary_agent.agent")
    logger.info("\nThen run this orchestrator.\n")

    # 에이전트가 준비될 때까지 대기
    await asyncio.sleep(2)

    # 오케스트레이터 실행
    orchestrator = A2AOrchestrator()
    await orchestrator.run_demo()


if __name__ == "__main__":
    asyncio.run(main())
