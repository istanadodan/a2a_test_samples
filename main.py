from fastapi import FastAPI
from typing import Any, Dict
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from orchestrator import A2AOrchestrator
from config.logging import setup_logger

load_dotenv()
logger = setup_logger()
orchestor = A2AOrchestrator()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI의 라이프사이클을 관리하는 제너레이터"""
    logger.info("🚀 Starting A2A Agent Host Server...")
    logger.info("🛖 에이전트 탐색 중")
    await orchestor.discover_all_agents()
    yield


app = FastAPI(title="A2A Agent Host Server", lifespan=lifespan)


@app.get("/")
def root():
    """서버상태 확인"""
    return {
        "service": "A2A Agent Host",
        "status": "running",
        "agents_discoverd": len(orchestor.agent_cards),
    }


@app.post("/agents", description="재탐색")
async def rediscover_all() -> Dict[str, Any]:
    discovered = await orchestor.discover_all_agents()
    return {
        "message": "전체 에이전트 재탐색 완료",
        "totals": len(discovered),
        "agents": list(discovered.keys()),
    }


from common.responses import TaskResponse, TaskRequest
from common.models import UserInput


@app.post("/chat")
async def chat(user_input: UserInput):
    """
    사용자 자연어 질의 입력
    1. 의도분석
    2. 에이전트 매칭
    3. 파라미터 추출
    4. 태스크 실행
    """

    try:
        result = await orchestor.process_user_input(user_input.message)

        return TaskResponse(
            agent=result["agent"],
            intent=result["intent"],
            result=result["result"],
            timestamp=result["timestamp"],
            status="complete",
        )
    except Exception as e:
        return {"error": str(e)}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8080)
