import uuid
from datetime import datetime, timezone
from typing import List, Optional
from sqlmodel import Field, SQLModel, Relationship
from sqlalchemy import Column, DateTime


class ChatMessageSource(SQLModel, table=True):
    __tablename__ = "chat_message_sources"

    id: Optional[int] = Field(default=None, primary_key=True)
    message_id: str = Field(foreign_key="chat_messages.id", nullable=False)
    document_id: Optional[str] = Field(
        default=None, foreign_key="documents.id", nullable=True
    )
    document_name: str = Field(nullable=False)
    document_version: Optional[str] = None
    chunk_index: Optional[int] = None
    snippet: str = Field(nullable=False)
    previous_snippet: Optional[str] = None
    next_snippet: Optional[str] = None
    page_number: Optional[int] = None
    similarity_score: float = Field(nullable=False)
    retrieved_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False),
    )

    # Relation to ChatMessage
    message: Optional["ChatMessage"] = Relationship(back_populates="sources")


class ChatMessage(SQLModel, table=True):
    __tablename__ = "chat_messages"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    session_id: str = Field(foreign_key="chat_sessions.id", nullable=False)
    sender: str = Field(nullable=False) # 'user' or 'bot'
    content: str = Field(nullable=False)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )

    # Relation to ChatSession
    session: Optional["ChatSession"] = Relationship(back_populates="messages")

    # Relation to ChatMessageSource
    sources: List["ChatMessageSource"] = Relationship(
        back_populates="message",
        sa_relationship_kwargs={"cascade": "all, delete-orphan", "lazy": "selectin"},
    )

class ChatSession(SQLModel, table=True):
    __tablename__ = "chat_sessions"

    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    user_id: int = Field(foreign_key="users.id", nullable=False)
    title: str = Field(nullable=False)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_column=Column(DateTime(timezone=True), nullable=False)
    )
    # Relation to ChatMessage
    messages: List[ChatMessage] = Relationship(
        back_populates="session", 
        sa_relationship_kwargs={"cascade": "all, delete-orphan", "lazy": "selectin"}
    )