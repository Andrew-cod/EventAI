from fastapi import APIRouter, HTTPException, Depends, status
from bson import ObjectId
from datetime import datetime, timezone

from models.event import EventCreate, EventUpdate, EventResponse
from database import events_collection, photos_collection, comments_collection
from utils.auth import require_auth
from utils.helpers import generate_share_hash

router = APIRouter(prefix="/api/events", tags=["Events"])


def event_doc_to_response(doc: dict, photo_count: int = 0) -> EventResponse:
    return EventResponse(
        id=str(doc["_id"]),
        name=doc["name"],
        event_type=doc["event_type"],
        date_time=doc["date_time"],
        location=doc["location"],
        description=doc.get("description"),
        organizer_id=doc["organizer_id"],
        organizer_name=doc["organizer_name"],
        share_hash=doc["share_hash"],
        photo_count=photo_count,
        created_at=doc["created_at"],
    )


@router.post("/", response_model=EventResponse, status_code=201)
async def create_event(event: EventCreate, user=Depends(require_auth)):
    doc = {
        "name": event.name,
        "event_type": event.event_type.value,
        "date_time": event.date_time,
        "location": event.location,
        "description": event.description,
        "organizer_id": str(user["_id"]),
        "organizer_name": user["name"],
        "share_hash": generate_share_hash(),
        "created_at": datetime.now(timezone.utc),
    }
    result = await events_collection.insert_one(doc)
    doc["_id"] = result.inserted_id
    return event_doc_to_response(doc)


@router.get("/", response_model=list[EventResponse])
async def list_events(user=Depends(require_auth)):
    events = []
    cursor = events_collection.find({"organizer_id": str(user["_id"])}).sort("created_at", -1)
    async for doc in cursor:
        count = await photos_collection.count_documents({"event_id": str(doc["_id"])})
        events.append(event_doc_to_response(doc, count))
    return events


@router.get("/{event_id}", response_model=EventResponse)
async def get_event(event_id: str, user=Depends(require_auth)):
    doc = await events_collection.find_one({"_id": ObjectId(event_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Event not found")
    if doc["organizer_id"] != str(user["_id"]):
        raise HTTPException(status_code=403, detail="Not your event")
    count = await photos_collection.count_documents({"event_id": event_id})
    return event_doc_to_response(doc, count)


@router.put("/{event_id}", response_model=EventResponse)
async def update_event(event_id: str, event: EventUpdate, user=Depends(require_auth)):
    doc = await events_collection.find_one({"_id": ObjectId(event_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Event not found")
    if doc["organizer_id"] != str(user["_id"]):
        raise HTTPException(status_code=403, detail="Not your event")

    updates = {k: v for k, v in event.model_dump().items() if v is not None}
    if "event_type" in updates:
        updates["event_type"] = updates["event_type"].value

    if updates:
        await events_collection.update_one({"_id": ObjectId(event_id)}, {"$set": updates})

    updated = await events_collection.find_one({"_id": ObjectId(event_id)})
    count = await photos_collection.count_documents({"event_id": event_id})
    return event_doc_to_response(updated, count)


@router.delete("/{event_id}", status_code=204)
async def delete_event(event_id: str, user=Depends(require_auth)):
    doc = await events_collection.find_one({"_id": ObjectId(event_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Event not found")
    if doc["organizer_id"] != str(user["_id"]):
        raise HTTPException(status_code=403, detail="Not your event")

    # Delete all related photos and comments
    photo_cursor = photos_collection.find({"event_id": event_id})
    async for photo in photo_cursor:
        await comments_collection.delete_many({"photo_id": str(photo["_id"])})
    await photos_collection.delete_many({"event_id": event_id})
    await events_collection.delete_one({"_id": ObjectId(event_id)})


@router.get("/{event_id}/share")
async def get_share_link(event_id: str, user=Depends(require_auth)):
    doc = await events_collection.find_one({"_id": ObjectId(event_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Event not found")
    if doc["organizer_id"] != str(user["_id"]):
        raise HTTPException(status_code=403, detail="Not your event")
    return {"share_hash": doc["share_hash"], "share_url": f"/share/{doc['share_hash']}"}
