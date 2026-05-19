from typing import List
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy.sql.elements import BinaryExpression
from app.models.audit import AuditLog


class CRUDAudit:
    async def get_multi_by_filters(
        self,
        db: AsyncSession,
        *filters: BinaryExpression,
        offset: int = 0,
        limit: int = 100,
    ) -> List[AuditLog]:
        """Retrieve multiple audit log with pagination and sorting."""
        statement = (
            select(AuditLog)
            .where(*filters)
            .offset(offset)
            .limit(limit)
            .order_by(AuditLog.timestamp.desc())
        )
        result = await db.exec(statement)
        return result.all()

    async def create(
        self,
        db: AsyncSession,
        action: str,
        endpoint: str,
        user_identity: str = "ANONYMOUS",
        status: str = "SUCCESS",
        details: str = None,
        resource_action: str = None,
    ) -> AuditLog:
        """
        Record activity into the audit_logs table.
        """
        log_entry = AuditLog(
            action=action,
            resource_action=resource_action,
            endpoint=endpoint,
            user_identity=user_identity,
            status=status,
            details=details,
        )

        db.add(log_entry)
        await db.commit()
        await db.refresh(log_entry)

        return log_entry


audit = CRUDAudit()
