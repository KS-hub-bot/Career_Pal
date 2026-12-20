from fastapi import FastAPI, Path
from pydantic import BaseModel, Field

from . import llm
from .agent import Agent
from .memory import Memory
from .schema import Preferences

app = FastAPI(title="CareerPal", version="1.0")
_agents: dict[str, Agent] = {}


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=40, pattern=r"^[\w-]+$")
    message: str = Field(min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    reply: str
    preferences: Preferences


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    if req.session_id not in _agents:
        _agents[req.session_id] = Agent(llm.get_client(), Memory(req.session_id))
    agent = _agents[req.session_id]
    return ChatResponse(reply=agent.chat(req.message), preferences=agent.memory.prefs)


@app.get("/preferences/{session_id}", response_model=Preferences)
def preferences(session_id: str = Path(min_length=1, max_length=40, pattern=r"^[\w-]+$")):
    return Memory(session_id).prefs
