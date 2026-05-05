from datetime import datetime, timezone
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select
from app.models.chat import ChatSession, ChatMessage, ChatMessageSource


class CRUDChat:
    async def create_session(
        self, session: AsyncSession, user_id: int, title: str
    ) -> ChatSession:
        """Create a new chat session in the database."""
        db_session = ChatSession(user_id=user_id, title=title)
        session.add(db_session)
        await session.commit()
        await session.refresh(db_session)
        return db_session

    async def get_user_sessions(
        self, session: AsyncSession, user_id: int
    ) -> list[ChatSession]:
        """Retrieve all chat sessions for a user, ordered by most recently updated."""
        statement = (
            select(ChatSession)
            .where(ChatSession.user_id == user_id)
            .order_by(ChatSession.updated_at.desc())
        )

        result = await session.exec(statement)
        return result.all()

    async def create_message(
        self, session: AsyncSession, session_id: str, sender: str, content: str
    ) -> ChatMessage:
        """Create a new chat message in the database linked to a specific session."""
        # Create the message
        db_msg = ChatMessage(session_id=session_id, sender=sender, content=content)
        session.add(db_msg)

        # Update the session's updated_at timestamp
        statement = select(ChatSession).where(ChatSession.id == session_id)
        result = await session.exec(statement)
        chat_session = result.first()
        if chat_session:
            chat_session.updated_at = datetime.now(timezone.utc)
            session.add(chat_session)

        await session.commit()
        await session.refresh(db_msg)

        return db_msg

    async def create_message_sources(
        self,
        session: AsyncSession,
        message_id: str,
        sources: list[dict],
        retrieved_at: datetime,
    ) -> None:
        """
        Persist ChatMessageSource snapshot records for a bot message.
        Called after the Core AI response is received, before SSE streaming.
        """
        for source in sources:
            record = ChatMessageSource(
                message_id=message_id,
                document_id=source.get("document_id"),
                document_name=source.get("document_name", ""),
                document_version=source.get("document_version"),
                chunk_index=source.get("chunk_index"),
                snippet=source.get("snippet", ""),
                previous_snippet=source.get("previous_snippet"),
                next_snippet=source.get("next_snippet"),
                page_number=source.get("page_number"),
                similarity_score=source.get("similarity_score", 0.0),
                retrieved_at=retrieved_at,
            )
            session.add(record)
        if sources:
            await session.commit()

    async def get_session_messages(
        self, session: AsyncSession, session_id: str, user_id: int
    ):
        """Retrieve message history for a specific session (with user ownership validation)."""
        # Validate session ownership
        session_statement = select(ChatSession).where(
            ChatSession.id == session_id, ChatSession.user_id == user_id
        )
        session_result = await session.exec(session_statement)
        if not session_result.first():
            return None

        # Retrieve messages
        msg_statement = (
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.asc())
        )

        msg_result = await session.exec(msg_statement)
        return msg_result.all()


chat = CRUDChat()
