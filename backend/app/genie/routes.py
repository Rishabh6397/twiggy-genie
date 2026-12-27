import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user
from app.db.database import get_db
from app.db.models import User
from app.config import settings
from app.genie import agent, llm
from app.genie.engine import respond

router = APIRouter(prefix="/api/genie")


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    # Dishes shown in the last reply, so "add the first one" knows what "first" means.
    last_dish_ids: list[str] = Field(default_factory=list, max_length=10)


@router.post("/chat")
def chat(body: ChatIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return respond(db, user, body.message, body.last_dish_ids)


class AgentIn(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


@router.get("/agent/status")
def agent_status(user: User = Depends(get_current_user)):
    """The web app uses this to choose between the LLM agent and the rule-based search assistant."""
    return {"enabled": llm.configured(), "model": settings.llm_model if llm.configured() else None}


@router.post("/agent/chat")
async def agent_chat(body: AgentIn, user: User = Depends(get_current_user)):
    """Server-sent events: tool_call, tool_result, cart, preview, order, text, done."""
    if not llm.configured():
        raise HTTPException(503, "The Genie agent needs an LLM key. Set LLM_API_KEY (or GEMINI_API_KEY) on the server.")
    user_id = user.id

    async def stream():
        async for event in agent.run(user_id, body.message):
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        stream(), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/agent/reset")
def agent_reset(user: User = Depends(get_current_user)):
    agent.reset(user.id)
    return {"ok": True}
