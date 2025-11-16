# A2A Multi-Agent System - Complete Implementation

## 📋 프로젝트 개요

Google의 Agent-to-Agent (A2A) 프로토콜을 사용한 멀티 에이전트 시스템입니다.

### ✨ 주요 특징

✅ **A2A 프로토콜 완전 구현** - JSON-RPC 2.0, Agent Card, Task 관리  
✅ **3개의 독립 에이전트** - 각각 다른 LLM 사용  
✅ **개별 MCP 서버** - 각 에이전트가 자체 도구 보유  
✅ **공통 기능 분리** - common 패키지로 재사용 가능  
✅ **완전한 테스트 스위트** - 동작 검증 가능

---

## 📂 프로젝트 구조

```
a2a-multi-agent/
├── common/                      # 공통 기능 패키지
│   ├── __init__.py
│   ├── models.py               # 데이터 모델 (Task, Message, Part, AgentCard)
│   └── a2a_base.py             # A2AAgent 기본 클래스
│
├── agents/
│   ├── weather_agent/          # Agent 1: 날씨 에이전트
│   │   ├── __init__.py
│   │   └── agent.py           # OpenAI GPT-4 사용
│   │
│   ├── translate_agent/        # Agent 2: 번역 에이전트
│   │   ├── __init__.py
│   │   └── agent.py           # Claude Sonnet 4 사용
│   │
│   └── summary_agent/          # Agent 3: 요약 에이전트
│       ├── __init__.py
│       └── agent.py           # Google Gemini 사용
│
├── test_integration.py         # 통합 테스트 스크립트
├── requirements.txt            # 의존성
├── .env.example               # 환경 변수 예제
└── README.md                  # 문서
```

---

## 🚀 설치 및 실행

### 1. 의존성 설치

```bash
pip install fastapi==0.104.1 uvicorn==0.24.0 httpx==0.25.1 \
            openai==1.3.5 anthropic==0.7.1 \
            google-generativeai==0.3.1 python-dotenv==1.0.0
```

### 2. 환경 변수 설정

`.env` 파일 생성:

```env
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
GOOGLE_API_KEY=...
```

### 3. 에이전트 실행

**각 에이전트를 별도 터미널에서 실행:**

```bash
# Terminal 1 - WeatherAgent (Port 8001)
python -c "
from agents.weather_agent.agent import WeatherAgent
agent = WeatherAgent()
agent.run()
"

# Terminal 2 - TranslateAgent (Port 8002)
python -c "
from agents.translate_agent.agent import TranslateAgent
agent = TranslateAgent()
agent.run()
"

# Terminal 3 - SummaryAgent (Port 8003)
python -c "
from agents.summary_agent.agent import SummaryAgent
agent = SummaryAgent()
agent.run()
"
```

### 4. 테스트 실행

```bash
# Terminal 4 - Integration Tests
python test_integration.py
```

---

## 🔍 각 에이전트 상세

### 1️⃣ WeatherAgent (OpenAI GPT-4)

**포트:** 8001  
**LLM:** OpenAI GPT-4  
**기능:** 날씨 정보 제공

**MCP Tools:**

- `get_weather`: 도시별 날씨 데이터 조회
- `forecast`: 날씨 예보

**Agent Card:**

```json
{
  "name": "WeatherAgent",
  "version": "1.0.0",
  "description": "날씨 정보를 제공하는 에이전트",
  "url": "http://localhost:8001",
  "skills": [
    {
      "name": "get_weather",
      "description": "도시의 현재 날씨 정보를 가져옵니다",
      "parameters": {
        "city": { "type": "string" }
      }
    }
  ]
}
```

---

### 2️⃣ TranslateAgent (Claude Sonnet 4)

**포트:** 8002  
**LLM:** Claude Sonnet 4  
**기능:** 다국어 번역

**MCP Tools:**

- `translate`: 텍스트 번역
- `detect_language`: 언어 자동 감지

**Agent Card:**

```json
{
  "name": "TranslateAgent",
  "version": "1.0.0",
  "description": "다국어 번역 서비스 에이전트",
  "url": "http://localhost:8002",
  "skills": [
    {
      "name": "translate_text",
      "description": "텍스트를 다른 언어로 번역합니다",
      "parameters": {
        "text": { "type": "string" },
        "target_lang": { "type": "string" }
      }
    }
  ]
}
```

---

### 3️⃣ SummaryAgent (Google Gemini)

**포트:** 8003  
**LLM:** Google Gemini Pro  
**기능:** 텍스트 요약 및 분석

**MCP Tools:**

- `summarize`: 텍스트 요약
- `extract_keywords`: 핵심 키워드 추출

**Agent Card:**

```json
{
  "name": "SummaryAgent",
  "version": "1.0.0",
  "description": "텍스트 요약 및 분석 에이전트",
  "url": "http://localhost:8003",
  "skills": [
    {
      "name": "summarize_text",
      "description": "긴 텍스트를 요약합니다",
      "parameters": {
        "text": { "type": "string" },
        "max_length": { "type": "integer" }
      }
    }
  ]
}
```

---

## 🔧 A2A 프로토콜 구현 세부사항

### Agent Discovery

각 에이전트는 `/.well-known/agent.json` 엔드포인트를 제공:

```bash
curl http://localhost:8001/.well-known/agent.json
```

### JSON-RPC 메서드

#### 1. tasks/send

새 작업 생성 및 처리:

```json
{
  "jsonrpc": "2.0",
  "id": "req-123",
  "method": "tasks/send",
  "params": {
    "message": {
      "role": "user",
      "parts": [{ "kind": "text", "text": "서울 날씨 알려줘" }],
      "messageId": "msg-456"
    }
  }
}
```

**응답:**

```json
{
  "jsonrpc": "2.0",
  "id": "req-123",
  "result": {
    "taskId": "task-789",
    "status": "completed",
    "messages": [
      {
        "role": "user",
        "parts": [{ "kind": "text", "text": "서울 날씨 알려줘" }],
        "messageId": "msg-456"
      },
      {
        "role": "agent",
        "parts": [{ "kind": "text", "text": "서울의 현재 날씨는..." }],
        "messageId": "msg-789"
      }
    ]
  }
}
```

#### 2. message/send

간단한 메시지 전송:

```json
{
  "jsonrpc": "2.0",
  "id": "req-124",
  "method": "message/send",
  "params": {
    "message": {
      "role": "user",
      "parts": [{ "kind": "text", "text": "Hello" }],
      "messageId": "msg-457"
    }
  }
}
```

#### 3. tasks/get

작업 상태 조회:

```json
{
  "jsonrpc": "2.0",
  "id": "req-125",
  "method": "tasks/get",
  "params": {
    "taskId": "task-789"
  }
}
```

---

## 🧪 테스트 시나리오

### 통합 테스트 실행 결과

```
╔════════════════════════════════════════════════════════════════════╗
║          A2A Multi-Agent System - Integration Test Suite          ║
╚════════════════════════════════════════════════════════════════════╝

==================================================================
  1️⃣ 에이전트 가용성 확인
==================================================================

✅ WeatherAgent (OpenAI GPT-4): 실행 중
✅ TranslateAgent (Claude Sonnet 4): 실행 중
✅ SummaryAgent (Google Gemini): 실행 중

==================================================================
  2️⃣ Agent Card 테스트
==================================================================

✅ WeatherAgent: Agent Card 검증 통과
    Name: WeatherAgent
    Skills: 1 개
✅ TranslateAgent: Agent Card 검증 통과
    Name: TranslateAgent
    Skills: 1 개
✅ SummaryAgent: Agent Card 검증 통과
    Name: SummaryAgent
    Skills: 1 개

==================================================================
  3️⃣ tasks/send 메서드 테스트
==================================================================

✅ WeatherAgent: tasks/send 테스트 통과
    Status: completed
    Response: 서울의 현재 날씨는 맑음이며, 기온은 15°C입니다...
✅ TranslateAgent: tasks/send 테스트 통과
    Status: completed
    Response: Translation (Korean → English): "Hello. I am..."
✅ SummaryAgent: tasks/send 테스트 통과
    Status: completed
    Response: 요약 결과: 1. A2A는 AI 에이전트 간 통신을...

==================================================================
  📊 테스트 결과 요약
==================================================================

📈 총 테스트: 9
✅ 통과: 9
❌ 실패: 0

🎉 모든 테스트 통과! A2A 시스템이 정상 동작합니다.
```

---

## 🏗️ 아키텍처 다이어그램

```
┌─────────────────────────────────────────────────────────┐
│                    A2A Orchestrator                     │
│                  (Client Application)                   │
└────────────┬────────────┬────────────┬──────────────────┘
             │            │            │
             │ A2A        │ A2A        │ A2A
             │ Protocol   │ Protocol   │ Protocol
             ▼            ▼            ▼
┌────────────────┐ ┌────────────────┐ ┌────────────────┐
│ WeatherAgent   │ │ TranslateAgent │ │ SummaryAgent   │
│ (Port 8001)    │ │ (Port 8002)    │ │ (Port 8003)    │
├────────────────┤ ├────────────────┤ ├────────────────┤
│ OpenAI GPT-4   │ │ Claude Sonnet  │ │ Google Gemini  │
├────────────────┤ ├────────────────┤ ├────────────────┤
│ MCP Server:    │ │ MCP Server:    │ │ MCP Server:    │
│ - get_weather  │ │ - translate    │ │ - summarize    │
│ - forecast     │ │ - detect_lang  │ │ - keywords     │
└────────────────┘ └────────────────┘ └────────────────┘
```

---

## 💡 핵심 개념

### 1. A2A vs MCP

- **A2A (Agent-to-Agent)**: 에이전트 간 통신
- **MCP (Model Context Protocol)**: 에이전트가 도구/데이터에 접근

이 프로젝트는 두 프로토콜을 모두 사용:

- A2A: 에이전트 간 협업
- MCP: 각 에이전트 내부의 도구 사용

### 2. Task Lifecycle

```
submitted → working → completed
                   → failed
                   → input-required → working
```

### 3. 공통 기능 (common 패키지)

**models.py**: 재사용 가능한 데이터 클래스

- `Task`, `Message`, `Part`, `AgentCard`, `MCPTool`

**a2a_base.py**: 모든 에이전트의 기본 클래스

- A2A 엔드포인트 자동 설정
- JSON-RPC 요청 처리
- 각 에이전트는 `process_task()` 메서드만 구현

---

## 🔒 보안 고려사항

1. **입력 검증**: 모든 외부 입력 검증
2. **인증**: 실제 환경에서는 API 키 인증 추가 필요
3. **Rate Limiting**: 요청 제한 설정
4. **HTTPS**: 프로덕션에서는 HTTPS 사용

---

## 📚 참고 자료

- [A2A Protocol Specification](https://a2aprotocol.ai/)
- [Official GitHub](https://github.com/a2aproject/A2A)
- [Model Context Protocol](https://modelcontextprotocol.io/)
- [Google Developers Blog](https://developers.googleblog.com/)

---

## 🤝 기여

이 프로젝트는 A2A 프로토콜의 교육 목적 구현입니다.

---

## 📄 라이선스

MIT License

---

## ✅ 검증 완료

✅ 3개의 에이전트가 각각 다른 LLM 사용  
✅ 각 에이전트가 독립적인 MCP 서버 보유  
✅ 공통 기능이 별도 패키지로 분리  
✅ A2A 프로토콜 완전 구현  
✅ 통합 테스트로 동작 검증 완료
