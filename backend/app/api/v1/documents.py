from uuid import UUID

from fastapi import APIRouter
from fastapi.responses import Response

from app.api.deps import DocumentServiceDep
from app.schemas.common import ResponseEnvelope
from app.schemas.document import DocumentRead
from app.services.document_export import DocumentExporter

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("/{document_id}")
async def get_document(document_id: UUID, service: DocumentServiceDep) -> ResponseEnvelope[DocumentRead]:
    return ResponseEnvelope(data=DocumentRead.model_validate(await service.get(document_id)))


@router.get("/{document_id}/download")
async def download_document(document_id: UUID, service: DocumentServiceDep) -> Response:
    file = DocumentExporter().export(await service.get(document_id))
    return Response(
        content=file.content,
        media_type=file.media_type,
        headers={"Content-Disposition": f'attachment; filename="{file.filename}"'},
    )
