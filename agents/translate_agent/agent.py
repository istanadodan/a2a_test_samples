# ============================================
# agents/translate_agent/agent.py - Agent 2: 번역 에이전트 (Claude)
# ============================================

import anthropic
from common.a2a_base import A2AAgent, AgentCard, MCPTool, Message, Part
from typing import List


class TranslateAgent(A2AAgent):
    """텍스트 번역 에이전트 - Claude Sonnet 사용"""

    def __init__(self):
        super().__init__(
            name="TranslateAgent",
            version="1.0.0",
            description="다국어 번역 서비스 에이전트",
            port=8002,
        )
        self.client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        print(f"✅ TranslateAgent initialized on port {self.port}")

    def get_agent_card(self) -> AgentCard:
        return AgentCard(
            name=self.name,
            version=self.version,
            description=self.description,
            url=f"http://localhost:{self.port}",
            skills=[
                {
                    "name": "translate_text",
                    "description": "텍스트를 다른 언어로 번역합니다",
                    "parameters": {
                        "text": {"type": "string", "description": "번역할 텍스트"},
                        "target_lang": {"type": "string", "description": "목표 언어"},
                    },
                }
            ],
        )

    async def get_mcp_tools(self) -> List[MCPTool]:
        return [
            MCPTool(
                name="translate",
                description="언어 감지 및 번역 수행",
                parameters={
                    "type": "object",
                    "properties": {
                        "text": {"type": "string"},
                        "target_lang": {
                            "type": "string",
                            "enum": ["ko", "en", "ja", "zh"],
                        },
                    },
                    "required": ["text", "target_lang"],
                },
            )
        ]

    async def detect_language(self, text: str) -> str:
        """MCP 도구: 언어 감지"""
        # 간단한 언어 감지 시뮬레이션
        if any(ord(c) >= 0x3131 and ord(c) <= 0x318E for c in text):
            return "ko"
        elif any(ord(c) >= 0x4E00 and ord(c) <= 0x9FFF for c in text):
            return "zh"
        return "en"

    async def process_task(self, message: Message) -> List[Message]:
        """Claude로 번역 처리"""
        user_text = next((p.text for p in message.parts if p.kind == "text"), "") or ""

        # MCP 도구로 언어 감지
        source_lang = await self.detect_language(user_text)

        # Claude로 번역
        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            messages=[
                {
                    "role": "user",
                    "content": f"다음 텍스트를 '{source_lang}' 언어로 번역해주세요:\n\n{user_text}",
                }
            ],
        )

        answer = response.content[0].text

        return [
            Message(
                role="agent",
                parts=[Part(kind="text", text=answer)],
                message_id=str(uuid.uuid4()),
            )
        ]
