from typing import Annotated

from pydantic import BaseModel, StringConstraints

class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None

class CreateSessionRequest(BaseModel):
    title: str

class RenameSessionRequest(BaseModel):
    # StringConstraints strips first, then applies min_length, so a title of
    # only spaces is rejected. Field(strip_whitespace=...) is Pydantic v1 and
    # silently does nothing here, which lets a blank title through.
    title: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
    ]
