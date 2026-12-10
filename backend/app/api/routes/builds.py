from typing import Annotated

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, StringConstraints

from app.api.dependencies.orchestrator import get_orchestrator
from app.api.dependencies.user import current_user
from app.repositories import builds
from app.services.orchestrator import YouIOrchestrator

router = APIRouter(prefix="/conversations/{conversation_id}")
User = Annotated[str, Depends(current_user)]
Orchestrator = Annotated[YouIOrchestrator, Depends(get_orchestrator)]


class EditRequest(BaseModel):
    edit_instruction: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


@router.post("/specs/{spec_id}/approve")
def approve(conversation_id: str, spec_id: str, user: User):
    return builds.approve_spec(conversation_id, user, spec_id)


@router.get("/builds")
def get_build(conversation_id: str, user: User):
    conversation = builds.owned_conversation(conversation_id, user)
    build_id = conversation.get("build_id")
    if not build_id:
        return {"build_id": None, "version": 0, "files": {}, "review_report": None}
    build = builds.get_build(conversation_id, user, build_id)
    return {
        "build_id": build.get("build_id"),
        "version": build.get("version"),
        "files": build.get("files", {}),
        "review_report": build.get("review_report"),
    }


@router.post("/builds")
def build(conversation_id: str, user: User, orchestrator: Orchestrator):
    return orchestrator.run_build(conversation_id, user)


@router.post("/edits")
def edit(conversation_id: str, request: EditRequest, user: User, orchestrator: Orchestrator):
    return orchestrator.run_edit(conversation_id, user, request.edit_instruction)


@router.post("/builds/revert")
def revert(conversation_id: str, user: User, orchestrator: Orchestrator):
    return orchestrator.revert_last_edit(conversation_id, user)


@router.get("/download")
def download(conversation_id: str, user: User, orchestrator: Orchestrator):
    return Response(orchestrator.build_zip_archive(conversation_id, user), media_type="application/zip",
                    headers={"Content-Disposition": 'attachment; filename="youi-project.zip"'})
