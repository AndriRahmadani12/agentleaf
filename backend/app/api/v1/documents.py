import re
from uuid import UUID

from fastapi import APIRouter
from fastapi.responses import Response

from app.api.deps import DocumentServiceDep
from app.schemas.common import ResponseEnvelope
from app.schemas.document import DocumentRead

router = APIRouter(prefix="/documents", tags=["documents"])

NON_FILENAME = re.compile(r"[^A-Za-z0-9]+")


@router.get("/{document_id}")
async def get_document(document_id: UUID, service: DocumentServiceDep) -> ResponseEnvelope[DocumentRead]:
    return ResponseEnvelope(data=DocumentRead.model_validate(await service.get(document_id)))


@router.get("/{document_id}/download")
async def download_document(document_id: UUID, service: DocumentServiceDep) -> Response:
    document = await service.get(document_id)
    filename = NON_FILENAME.sub("-", document.title).strip("-").lower() or "document"
    return Response(
        content=document.content,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}.md"'},
    )
