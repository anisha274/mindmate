"""
Shared contract: EVERY module agrees on these names and shapes.
Owner: whole team. Change only after telling everyone in the group.
"""
from typing import List, Literal, Optional
from pydantic import BaseModel, Field

Need = Literal["vent", "advice", "task", "unclear"]
NEEDS = ("vent", "advice", "task", "unclear")


class Task(BaseModel):
    id: str
    title: str
    steps: List[str]
    source: str = ""


class ChatRequest(BaseModel):
    session_id: str = Field(..., description="random id created by the browser")
    text: str


class ChatResponse(BaseModel):
    reply: str
    risk: bool = False
    need: Need = "unclear"
    follow_up: bool = False          # True when the bot is asking "talk, or a task?"
    task: Optional[Task] = None
    services: List[str] = []         # e.g. ["campus counselor"]
