from pydantic import BaseModel
from typing import Optional


class TaskRequest(BaseModel):
    """작업 요청"""

    task_type: str
    input_data: dict
    options: Optional[dict] = None


class TaskResponse(BaseModel):
    """작업 응답"""

    agent: str
    intent: str
    result: dict
    timestamp: str
    status: str
