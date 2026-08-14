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

    async def rename_session(
        self, session: AsyncSession, session_id: str, user_id: int, title: str
    ) -> ChatSession | None:
        """Rename a session. Scoped by user_id so one user cannot retitle another's."""
        statement = select(ChatSession).where(
            ChatSession.id == session_id, ChatSession.user_id == user_id
        )
        result = await session.exec(statement)
        db_session = result.first()
        if not db_session:
            return None

        db_session.title = title
        session.add(db_session)
        await session.commit()
        await session.refresh(db_session)
        return db_session

    async def delete_session(
        self, session: AsyncSession, session_id: str, user_id: int
    ) -> bool:
        """Delete a session and its messages. Scoped by user_id like rename."""
        statement = select(ChatSession).where(
            ChatSession.id == session_id, ChatSession.user_id == user_id
        )
        result = await session.exec(statement)
        db_session = result.first()
        if not db_session:
            return False

        # The messages/sources relationships cascade at the ORM level, so this
        # clears them too. The database has no ON DELETE CASCADE of its own.
        await session.delete(db_session)
        await session.commit()
        return True

    async def create_message(
        self,
        session: AsyncSession,
        session_id: str,
        sender: str,
        content: str,
        commit: bool = True,
    ) -> ChatMessage:
        """Create a new chat message in the database linked to a specific session.

        When ``commit=False`` the message (and the session ``updated_at`` bump) is
        flushed into the current transaction but NOT committed, so the caller can
        persist it atomically together with related rows (e.g. source snapshots)
        in a single transaction. ``ChatMessage.id`` is generated client-side, so
        it is already available after ``flush()`` without a ``refresh()``.
        """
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

        if commit:
            await session.commit()
            await session.refresh(db_msg)
        else:
            await session.flush()

        return db_msg

    async def create_message_sources(
        self,
        session: AsyncSession,
        message_id: str,
        sources: list[dict],
        retrieved_at: datetime,
        commit: bool = True,
    ) -> None:
        """
        Persist ChatMessageSource snapshot records for a bot message.

        When ``commit=False`` the rows are added to the current transaction but
        not committed, letting the caller commit message + sources atomically in
        one transaction.
        """
        for source in sources:
            # The column is nullable and carries a foreign key into documents.
            # The engine sends "" for a chunk indexed outside the upload flow —
            # every chunk in the current corpus, which was built by
            # ingest_local.py — and "" is not NULL, so Postgres checked the key,
            # found no such document, and failed the insert. Because message and
            # sources commit together, that took the answer down with it: every
            # reply vanished on reload and only the question came back.
            document_id = (source.get("document_id") or "").strip() or None
            record = ChatMessageSource(
                message_id=message_id,
                document_id=document_id,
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
        if sources and commit:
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
