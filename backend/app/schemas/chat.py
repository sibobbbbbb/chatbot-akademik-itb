from pydantic import BaseModel

class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None 

class CreateSessionRequest(BaseModel):
    title: str