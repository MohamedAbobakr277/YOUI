from datetime import datetime, timedelta, timezone
from functools import lru_cache
from uuid import uuid4

from pydantic import ValidationError
from pymongo.errors import DuplicateKeyError

from app.config.settings import get_settings
from app.domain.validation import validate_spec
from app.schemas.spec import DesignSpec
from app.repositories.specs import get_database, get_specs_collection


class BuildError(Exception):
    def __init__(self, status: int, message: str, **details):
        super().__init__(message)
        self.status = status
        self.detail = {"message": message, **details}


@lru_cache(maxsize=1)
def database():
    return get_database()


def conversation_filter(conversation_id, user_id):
    return {"$or": [{"_id": conversation_id}, {"id": conversation_id}], "user_id": user_id}


def claim_conversation(conversation_id, user_id):
    collection = database().conversations
    if collection.find_one(conversation_filter(conversation_id, user_id), {"_id": 1}):
        return
    try:
        collection.insert_one({
            "_id": conversation_id, "user_id": user_id, "revision": 0, "build_id": None,
        })
    except DuplicateKeyError:
        raise BuildError(404, "Conversation not found.") from None


def owned_conversation(conversation_id, user_id):
    doc = database().conversations.find_one(conversation_filter(conversation_id, user_id))
    if not doc:
        raise BuildError(404, "Conversation not found.")
    return doc


def link_spec(conversation_id, user_id, spec_id):
    database().conversations.update_one(
        conversation_filter(conversation_id, user_id),
        {"$set": {"spec_id": spec_id, "build_id": None}, "$inc": {"revision": 1}},
    )


def current_spec(conversation, user_id):
    conversation_id = conversation.get("id") or conversation.get("_id")
    spec = get_specs_collection(database()).find_one({
        "conversation_id": conversation_id, "user_id": user_id,
        "spec_id": conversation.get("spec_id"),
    }, {"_id": 0})
    if not spec:
        raise BuildError(409, "Conversation has no current specification.")
    return spec


def approve_spec(conversation_id, user_id, spec_id):
    conversation = owned_conversation(conversation_id, user_id)
    spec = current_spec(conversation, user_id)
    if spec["spec_id"] != spec_id or spec.get("status") != "approved":
        raise BuildError(409, "Only the current, validated specification can be approved.")
    try:
        data = DesignSpec.model_validate(spec).model_dump(mode="json")
    except ValidationError as exc:
        raise BuildError(422, str(exc)) from exc
    result = validate_spec(data)
    if not result.approved:
        raise BuildError(422, "Invalid specification.", reasons=result.reasons)
    approved_at = spec.get("approved_at") or datetime.now(timezone.utc).isoformat()
    get_specs_collection(database()).update_one(
        {"spec_id": spec_id, "user_id": user_id, "conversation_id": conversation_id},
        {"$set": {"approval_status": "user_approved", "approved_at": approved_at}},
    )
    return {"spec_id": spec_id, "approval_status": "user_approved", "approved_at": approved_at}


def reserve_attempt(user_id, conversation_id):
    # Three unique active slots make admission atomic across workers. Expired
    # attempts release their slot but remain available in the audit history.
    attempts = database().build_attempts
    attempts.create_index([("user_id", 1), ("slot", 1)], unique=True,
                          partialFilterExpression={"slot": {"$exists": True}})
    window = timedelta(seconds=get_settings().build_cooldown_seconds)
    while True:
        now = datetime.now(timezone.utc)
        attempts.update_many({"user_id": user_id, "slot": {"$exists": True},
                              "created_at": {"$lte": now - window}}, {"$unset": {"slot": ""}})
        for slot in range(3):
            try:
                inserted = attempts.insert_one({"user_id": user_id, "conversation_id": conversation_id,
                                                "created_at": now, "slot": slot})
                return inserted.inserted_id
            except DuplicateKeyError:
                continue
        active = list(attempts.find({"user_id": user_id, "slot": {"$exists": True}},
                                    {"created_at": 1}).sort("created_at", 1))
        if len(active) == 3:
            unlock = active[0]["created_at"].replace(tzinfo=timezone.utc) + window
            raise BuildError(429, "Build limit reached.", unlocks_at=unlock.isoformat())


def release_attempt(attempt_id):
    if attempt_id is not None:
        database().build_attempts.delete_one({"_id": attempt_id})


def get_build(conversation_id, user_id, build_id):
    record = database().builds.find_one({"_id": build_id, "user_id": user_id, "conversation_id": conversation_id})
    if not record:
        raise BuildError(404, "Build not found.")
    return record


def move_head(conversation_id, user_id, previous, revision, current):
    query = {**conversation_filter(conversation_id, user_id), "build_id": previous}
    if revision:
        query["revision"] = revision
    else:
        query["$and"] = [{"$or": [{"revision": 0}, {"revision": {"$exists": False}}]}]
    changed = database().conversations.update_one(
        query,
        {"$set": {"build_id": current}, "$inc": {"revision": 1}},
    )
    if not changed.matched_count:
        raise BuildError(409, "Conversation changed during this operation. Refresh and retry.")


def save_build(state):
    build_id = uuid4().hex
    record = {key: state[key] for key in (
        "conversation_id", "user_id", "spec_id", "spec", "version", "parent_version", "files", "review_report",
    )}
    database().builds.insert_one({
        "_id": build_id, "build_id": build_id, **record,
        "is_build_attempt": record["parent_version"] is None, "created_at": datetime.now(timezone.utc),
    })
    try:
        move_head(record["conversation_id"], record["user_id"], state["expected_head"], state["revision"], build_id)
    except BuildError:
        database().builds.delete_one({"_id": build_id})
        raise
    return build_id
