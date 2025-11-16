# ============================================
# agents/summary_agent/agent.py - Agent 3: 요약 에이전트 (Gemini)
# ============================================

import google.generativeai as genai
from common.a2a_base import A2AAgent, AgentCard, MCPTool, Message, Part
import os
import uuid
from typing import List


class SummaryAgent(A2AAgent):
    """텍스트 요약 에이전트 - Gemini 사용"""

    def __init__(self):
        super().__init__(
            name="SummaryAgent",
            version="1.0.0",
            description="텍스트 요약 및 분석 에이전트",
            port=8003,
        )
        genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
        self.model = genai.GenerativeModel("gemini-pro")
        print(f"✅ SummaryAgent initialized on port {self.port}")

    def get_agent_card(self) -> AgentCard:
        return AgentCard(
            name=self.name,
            version=self.version,
            description=self.description,
            url=f"http://localhost:{self.port}",
            skills=[
                {
                    "name": "summarize_text",
                    "description": "긴 텍스트를 요약합니다",
                    "parameters": {
                        "text": {"type": "string", "description": "요약할 텍스트"},
                        "max_length": {"type": "integer", "description": "최대 길이"},
                    },
                }
            ],
        )

    def get_mcp_tools(self) -> List[MCPTool]:
        return [
            MCPTool(
                name="extract_keywords",
                description="텍스트에서 핵심 키워드 추출",
                parameters={
                    "type": "object",
                    "properties": {"text": {"type": "string"}},
                    "required": ["text"],
                },
            )
        ]

    async def extract_keywords(self, text: str) -> List[str]:
        """MCP 도구: 키워드 추출"""
        # 간단한 키워드 추출 시뮬레이션
        words = text.split()
        return [w for w in words if len(w) > 3][:5]

    async def process_task(self, message: Message) -> List[Message]:
        """Gemini로 요약 처리"""
        user_text = next((p.text for p in message.parts if p.kind == "text"), "") or ""

        # MCP 도구로 키워드 추출
        keywords = await self.extract_keywords(user_text)

        # Gemini로 요약
        prompt = f"""다음 텍스트를 3문장으로 요약해주세요:

{user_text}

핵심 키워드: {', '.join(keywords)}"""

        response = self.model.generate_content(prompt)
        answer = response.text

        return [
            Message(
                role="agent",
                parts=[Part(kind="text", text=answer)],
                message_id=str(uuid.uuid4()),
            )
        ]
