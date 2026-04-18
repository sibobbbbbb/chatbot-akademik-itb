from typing import Any, Optional
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File,
    Form,
)
from sqlmodel.ext.asyncio.session import AsyncSession

from app import crud
from app import services
from app.api import deps
from app.core.route_handler import AuditLogRoute
from app.core.security import is_super_admin
from app.models.user import User
from app.models.document import Document, AccessLevel, DocumentStatus
from app.schemas.document import DocumentUpdate

router = APIRouter(route_class=AuditLogRoute)


# --- Endpoints for Super Admin only ---
@router.get("/users")
async def get_users(
    db: AsyncSession = Depends(deps.get_session),
    current_super_admin: User = Depends(deps.get_current_super_admin),
    skip: int = 0,
    limit: int = 100,
) -> Any:
    """Retrieve list of all users with pagination. Requires Super Admin privileges."""
    
    users = await crud.user.get_multi_by_filters(db, offset=skip, limit=limit)
    
    formatted_users = []
    for u in users:
        formatted_users.append({
            "id": u.id,
            "identity_number": u.identity_number,
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role,
            "is_admin": u.is_admin,
            "is_super_admin": is_super_admin(u.identity_number),
        })

    return {
        "data": formatted_users,
        "page": (skip // limit) + 1,
        "limit": limit,
    }

@router.post("/promote/{target_identity_number}")
async def promote_admin(
    target_identity_number: str,
    db: AsyncSession = Depends(deps.get_session),
    current_super_admin: User = Depends(deps.get_current_super_admin),
) -> Any:
    """Promote user to Admin. Requires Super Admin privileges."""

    # Get target user
    user_target = await crud.user.get_user_by_filters(
        db, User.identity_number == target_identity_number
    )

    # Handle error
    if not user_target:
        raise HTTPException(status_code=404, detail="User not found in database.")

    if user_target.is_admin:
        return {"message": f"User {user_target.full_name} is already an admin."}

    # Execute changes via CRUD
    updated_user = await crud.user.promote_to_admin(db, db_obj=user_target)

    return {
        "status": "success",
        "message": f"User {updated_user.full_name} ({updated_user.identity_number}) has been promoted to Admin.",
    }


@router.post("/demote/{target_identity_number}")
async def demote_admin(
    target_identity_number: str,
    db: AsyncSession = Depends(deps.get_session),
    current_super_admin: User = Depends(deps.get_current_super_admin),
) -> Any:
    """Demote user from Admin. Requires Super Admin privileges."""

    # Get target user
    user_target = await crud.user.get_user_by_filters(
        db, User.identity_number == target_identity_number
    )

    # Handle error
    if not user_target:
        raise HTTPException(status_code=404, detail="User not found in database.")

    if not user_target.is_admin:
        return {"message": f"User {user_target.full_name} is not an admin."}

    # Execute changes via CRUD
    updated_user = await crud.user.demote_from_admin(db, db_obj=user_target)

    return {
        "status": "success",
        "message": f"User {updated_user.full_name} ({updated_user.identity_number}) has been demoted from Admin.",
    }


# --- Endpoints for Admin and Super Admin ---
# --- Document management
@router.get("/documents")
async def get_all_documents(
    db: AsyncSession = Depends(deps.get_session),
    current_admin: User = Depends(deps.get_current_admin_user),
    skip: int = 0,
    limit: int = 100,
) -> Any:
    """Retrieve all documents (Admin only)."""
    documents = await crud.document.get_multi_by_filters(db, offset=skip, limit=limit)
    return {
        "data": documents,
        "page": (skip // limit) + 1,
        "limit": limit,
    }


@router.get("/documents/{document_id}")
async def get_document_detail(
    document_id: str,
    db: AsyncSession = Depends(deps.get_session),
    current_admin: User = Depends(deps.get_current_admin_user),
):
    """
    Retrieve detailed information about a specific document, including its metadata and replacement history.
    """
    doc = await crud.document.get_by_id(db, id=document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return doc


@router.post("/documents/upload", status_code=202)
async def upload_new_document(
    db: AsyncSession = Depends(deps.get_session),
    current_admin: User = Depends(deps.get_current_admin_user),
    # --- Form Data Fields ---
    file: UploadFile = File(...),
    name: str = Form(..., description="Document name/Major category"),
    version: Optional[str] = Form(None, description="Document version, e.g: v1, v2, etc."),
    year: Optional[int] = Form(None, description="Year the document is effective"),
    category: Optional[str] = Form(None),
    access_level: AccessLevel = Form(AccessLevel.PUBLIC),
    replaces_id: Optional[str] = Form(
        None, description="ID of old document being replaced (triggers supersession saga)"
    ),
    description: Optional[str] = Form(None),
) -> Any:
    """
    Upload a document.
    Returns 202 Accepted with document_id and job_id for status polling.
    """
    allowed_types = {
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400, detail="Only PDF and XLSX files are allowed."
        )

    doc_in = Document(
        filename=file.filename,
        name=name,
        version=version,
        year=year,
        category=category,
        access_level=access_level,
        replaces_id=replaces_id,
        description=description,
        uploaded_by=current_admin.id,
    )

    new_doc, job = await services.document_service.handle_upload(
        db=db,
        upload_file=file,
        doc_in=doc_in,
        uploaded_by=current_admin.id,
    )

    return {
        "document_id": new_doc.id,
        "job_id": job.id,
        "name": new_doc.name,
        "status": new_doc.status,
        "superseded_id": new_doc.replaces_id,
        "message": (
            "Document supersession complete."
            if new_doc.replaces_id
            else "Document uploaded and indexed successfully."
        ),
    }


@router.patch("/documents/{document_id}")
async def update_document_metadata(
    document_id: str,
    metadata_in: DocumentUpdate,
    db: AsyncSession = Depends(deps.get_session),
    current_admin: User = Depends(deps.get_current_admin_user),
) -> Any:
    """Update metadata and sync relevant fields to ChromaDB."""

    update_data = metadata_in.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(status_code=400, detail="No fields provided for update.")

    updated_doc = await services.document_service.update_metadata(
        db=db, document_id=document_id, metadata_in=update_data
    )
    return {
        "id": updated_doc.id,
        "updated_fields": list(update_data.keys()),
        "chromadb_synced": True,
    }


@router.delete("/documents/{document_id}")
async def delete_document(
    document_id: str,
    db: AsyncSession = Depends(deps.get_session),
    current_admin: User = Depends(deps.get_current_admin_user),
) -> Any:
    """Permanently delete a document from PostgreSQL and ChromaDB."""
    result = await services.document_service.delete_document(
        db=db, document_id=document_id
    )
    return result


@router.post("/documents/{document_id}/activate")
async def activate_document(
    document_id: str,
    db: AsyncSession = Depends(deps.get_session),
    current_admin: User = Depends(deps.get_current_admin_user),
):
    """Activate a document for versioning purposes."""
    updated_doc = await services.document_service.update_metadata(
        db, document_id, {"status": DocumentStatus.ACTIVE}
    )
    return {
        "id": updated_doc.id,
        "status": updated_doc.status,
        "chromadb_synced": True,
    }


@router.post("/documents/{document_id}/deactivate")
async def deactivate_document(
    document_id: str,
    db: AsyncSession = Depends(deps.get_session),
    current_admin: User = Depends(deps.get_current_admin_user),
):
    """Deactivate a document for versioning purposes."""
    updated_doc = await services.document_service.update_metadata(
        db, document_id, {"status": DocumentStatus.SUPERSEDED}
    )
    return {
        "id": updated_doc.id,
        "status": updated_doc.status,
        "chromadb_synced": True,
    }


# --- INDEXING JOBS MANAGEMENT

@router.get("/indexing")
async def get_all_indexing_jobs(
    db: AsyncSession = Depends(deps.get_session),
    current_admin: User = Depends(deps.get_current_admin_user),
    skip: int = 0,
    limit: int = 50,
) -> Any:
    """Retrieve all indexing jobs for monitoring."""

    jobs = await crud.indexing.get_multi_by_filters(db, offset=skip, limit=limit)

    return {
        "data": jobs,
        "page": (skip // limit) + 1,
        "limit": limit,
    }


@router.get("/indexing/{job_id}")
async def get_indexing_job_status(
    job_id: int,
    db: AsyncSession = Depends(deps.get_session),
    current_admin: User = Depends(deps.get_current_admin_user),
) -> Any:
    """Retrieve specific job status. Used by frontend React for polling progress."""
    job = await crud.indexing.get_by_id(db, id=job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Indexing job not found")

    return job


# --- AUDIT LOGS MANAGEMENT

@router.get("/audit-logs")
async def get_audit_logs(
    db: AsyncSession = Depends(deps.get_session),
    current_admin: User = Depends(deps.get_current_admin_user),
    skip: int = 0,
    limit: int = 100,
) -> Any:
    """Retrieve audit logs to display on the Admin Dashboard."""

    logs = await crud.audit.get_multi_by_filters(db, offset=skip, limit=limit)

    return {
        "data": logs,
        "page": (skip // limit) + 1,
        "limit": limit,
    }
