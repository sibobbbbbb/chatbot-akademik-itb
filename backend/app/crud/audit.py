from sqlmodel.ext.asyncio.session import AsyncSession
from app.models.audit import AuditLog

class CRUDAudit:
    async def create(
        self, 
        db: AsyncSession, 
        action: str, 
        endpoint: str, 
        user_identity: str = "ANONYMOUS",
        status: str = "SUCCESS",
        details: str = None
    ) -> AuditLog:
        """
        Record activity into the audit_logs table.
        """
        log_entry = AuditLog(
            action=action,
            endpoint=endpoint,
            user_identity=user_identity,
            status=status,
            details=details
        )
        
        db.add(log_entry)
        await db.commit()
        await db.refresh(log_entry)
        
        return log_entry

audit = CRUDAudit()