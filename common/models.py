# ============================================
# common/models.py - 공통 데이터 모델
# ============================================

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from datetime import datetime
from enum import Enum


class TaskStatus(Enum):
    SUBMITTED = "submitted"
    WORKING = "working"
    INPUT_REQUIRED = "input-required"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELED = "canceled"


class PartKind(Enum):
    TEXT = "text"
    FILE = "file"
    JSON = "json"


@dataclass
class Part:
    """A2A 메시지의 기본 단위"""

    kind: str
    text: Optional[str] = None
    data: Optional[Dict[str, Any]] = None

    def to_dict(self):
        result = {"kind": self.kind, "data": {}}
        if self.text:
            result["text"] = self.text
        if self.data:
            result["data"] = self.data
        return result


@dataclass
class Message:
    """에이전트 간 메시지"""

    role: str  # "user" or "agent"
    parts: List[Part]
    message_id: str
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self):
        return {
            "role": self.role,
            "parts": [p.to_dict() for p in self.parts],
            "messageId": self.message_id,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class Task:
    """A2A 작업"""

    task_id: str
    status: TaskStatus
    messages: List[Message]
    artifacts: List[Dict[str, Any]] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def to_dict(self):
        return {
            "taskId": self.task_id,
            "status": self.status.value,
            "messages": [m.to_dict() for m in self.messages],
            "artifacts": self.artifacts,
            "createdAt": self.created_at.isoformat(),
            "updatedAt": self.updated_at.isoformat(),
        }


@dataclass
class AgentCard:
    """에이전트 카드 - 에이전트의 능력 정의"""

    name: str
    version: str
    description: str
    url: str
    skills: List[Dict[str, Any]]

    def to_dict(self):
        return {
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "url": self.url,
            "skills": self.skills,
        }


@dataclass
class MCPTool:
    """MCP 도구 정의"""

    name: str
    description: str
    parameters: Dict[str, Any]

    def to_dict(self):
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters,
        }


from pydantic import BaseModel, Field


class UserInput(BaseModel):
    """사용자 입력 모델"""

    message: str = Field(..., description="사용자의 자연어 입력")
    context: Optional[dict] = None


class IntentResult(BaseModel):
    """intend 추론결과"""

    skill: str
    intent: str
    payload: dict
