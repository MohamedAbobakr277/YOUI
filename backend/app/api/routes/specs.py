from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from app.api.dependencies.user import optional_user
from app.exporters.json_export import export_spec_json
from app.exporters.pdf_export import export_spec_pdf
from app.repositories.specs import get_specs_collection

router = APIRouter()


@router.get("/specs/{spec_id}")
def download_spec(
    spec_id: str,
    format: str = Query(default="json", pattern="^(json|pdf|md)$"),
    user_id: str | None = Query(default=None),
    authenticated_user: str | None = Depends(optional_user),
) -> Response:
    collection = get_specs_collection()
    query: dict[str, str] = {"spec_id": spec_id}
    if user_id:
        query["user_id"] = user_id

    spec_doc = collection.find_one(query, {"_id": 0})
    if not spec_doc or (spec_doc.get("authenticated") and spec_doc["user_id"] != authenticated_user):
        raise HTTPException(
            status_code=404,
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
