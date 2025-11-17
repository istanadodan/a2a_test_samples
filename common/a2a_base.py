# ============================================
# common/a2a_base.py - A2A 기본 클래스
# ============================================

import uuid
from datetime import datetime
import json
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from common.models import AgentCard, MCPTool, Task, TaskStatus, Message, Part
from langchain.tools import StructuredTool
import logging

logger = logging.getLogger(__name__)


class A2AAgent(ABC):
    """A2A 에이전트 기본 클래스"""

    def __init__(self, name: str, version: str, description: str, port: int):
        self.name = name
        self.version = version
        self.description = description
        self.port = port
        self.app = FastAPI(title=name)
        self.tasks: Dict[str, Task] = {}

        # A2A 엔드포인트 설정
        self.setup_routes()

    def setup_routes(self):
        """A2A 프로토콜 엔드포인트 설정"""

        @self.app.get("/.well-known/agent.json")
        async def get_agent_card():
            return (await self.get_agent_card()).to_dict()

        @self.app.post("/execute")
        async def handle_jsonrpc(request: Request):
            body = await request.json()
            logger.info(f"body={body}")

            method = body.get("method")
            params = body.get("params", {})
            request_id = body.get("id")

            if method == "tasks/send":
                result = await self.handle_task_send(params)
            elif method == "message/send":
                result = await self.handle_message_send(params)
            elif method == "tasks/get":
                result = await self.handle_task_get(params)
            else:
                return JSONResponse(
                    {
                        "jsonrpc": "2.0",
                        "id": request_id,
                        "error": {"code": -32601, "message": "Method not found"},
                    },
                    status_code=400,
                )

            return {"jsonrpc": "2.0", "id": request_id, "result": result}

    @abstractmethod
    async def get_agent_card(self) -> AgentCard:
        """에이전트 카드 반환"""
        pass

    @abstractmethod
    async def process_task(self, message: Message) -> List[Message]:
        """작업 처리 - 각 에이전트가 구현"""
        pass

    @abstractmethod
    async def get_mcp_tools(self) -> list[StructuredTool]:
        """MCP 도구 목록 반환"""
        pass

    async def handle_task_send(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """tasks/send 메서드 처리"""
        task_id = str(uuid.uuid4())

        # 메시지 파싱
        msg_data = params.get("message", {})
        message = Message(
            role=msg_data.get("role", "user"),
            parts=[Part(**p) for p in msg_data.get("parts", [])],
            message_id=msg_data.get("messageId", str(uuid.uuid4())),
        )

        # Task 생성
        task = Task(task_id=task_id, status=TaskStatus.WORKING, messages=[message])
        self.tasks[task_id] = task

        # 비동기 처리
        try:
            response_messages: List[Message] = await self.process_task(message)
            task.messages.extend(response_messages)
            task.status = TaskStatus.COMPLETED
        except Exception as e:
            task.status = TaskStatus.FAILED
            error_msg = Message(
                role="agent",
                parts=[Part(kind="text", text=f"Error: {str(e)}")],
                message_id=str(uuid.uuid4()),
            )
            task.messages.append(error_msg)

        task.updated_at = datetime.now()
        return task.to_dict()

    async def handle_message_send(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """message/send 메서드 처리 (간단한 버전)"""
        msg_data = params.get("message", {})
        message = Message(
            role=msg_data.get("role", "user"),
            parts=[Part(**p) for p in msg_data.get("parts", [])],
            message_id=msg_data.get("messageId", str(uuid.uuid4())),
        )

        response_messages = await self.process_task(message)
        return {"messages": [m.to_dict() for m in response_messages]}

    async def handle_task_get(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """tasks/get 메서드 처리"""
        task_id = params.get("taskId", "")
        task = self.tasks.get(task_id)

        if not task:
            raise ValueError(f"Task {task_id} not found")

        return task.to_dict()

    def run(self):
        """에이전트 실행"""
        import uvicorn

        uvicorn.run(self.app, host="0.0.0.0", port=self.port)
