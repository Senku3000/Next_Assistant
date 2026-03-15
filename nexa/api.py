import uuid

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from nexa.agent import chat

app = FastAPI(title="Nexa Assistant")

# Store session thread IDs
sessions: dict[str, str] = {}


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None


class ToolInfo(BaseModel):
    name: str
    args: dict


class ChatResponse(BaseModel):
    reply: str
    session_id: str
    tools_used: list[ToolInfo]
    thinking: list[str]


@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    session_id = request.session_id or str(uuid.uuid4())

    if session_id not in sessions:
        sessions[session_id] = session_id

    try:
        result = chat(request.message, thread_id=session_id)
    except FileNotFoundError as e:
        result = {"reply": f"Setup required: {e}", "tools_used": [], "thinking": []}
    except Exception as e:
        result = {"reply": f"Error: {e}", "tools_used": [], "thinking": []}

    return ChatResponse(
        reply=result["reply"],
        session_id=session_id,
        tools_used=result["tools_used"],
        thinking=result["thinking"],
    )


@app.get("/health")
async def health():
    return {"status": "ok"}


# Serve frontend
app.mount("/static", StaticFiles(directory="frontend"), name="static")



@app.get("/")
async def serve_frontend():
    return FileResponse("frontend/index.html")
