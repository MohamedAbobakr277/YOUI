from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response
from pymongo.errors import PyMongoError

from app.api.dependencies.auth import require_active_user
from app.exporters.json_export import export_spec_json
from app.exporters.pdf_export import export_spec_pdf
from app.models.user import UserDocument
from app.repositories.specs import get_specs_collection

router = APIRouter()


@router.get("/specs/{spec_id}")
def download_spec(
    spec_id: str,
    format: str = Query(default="json", pattern="^(json|pdf|md)$"),
    current_user: UserDocument = Depends(require_active_user),
) -> Response:
    try:
        collection = get_specs_collection()
        # Enforce ownership strictly from the verified authenticated user.
        spec_doc = collection.find_one(
            {"spec_id": spec_id, "user_id": current_user.id},
            {"_id": 0},
        )
    except (PyMongoError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"error": {"code": "DATABASE_UNAVAILABLE", "message": "Unable to retrieve specification."}},
        )

    if not spec_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": {"code": "SPEC_NOT_FOUND", "message": "Specification not found."}},
        )

    if format == "json":
        content = export_spec_json(spec_doc)
        return Response(
            content=content,
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{spec_id}.json"'},
        )

    if format == "pdf":
        content = export_spec_pdf(spec_doc)
        return Response(
            content=content,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{spec_id}.pdf"'},
        )

    markdown_text = spec_doc.get("formatted_doc_text", "")
    return Response(
        content=markdown_text.encode("utf-8"),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{spec_id}.md"'},
    )
