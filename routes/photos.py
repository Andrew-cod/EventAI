import os
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from bson import ObjectId
from datetime import datetime, timezone

from models.photo import PhotoResponse, CommentCreate, CommentResponse
from database import events_collection, photos_collection, comments_collection
from utils.auth import require_auth, get_current_user
from utils.helpers import generate_unique_filename, validate_image_file
from config import get_settings

settings = get_settings()
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "uploads")

router = APIRouter(prefix="/api", tags=["Photos"])


@router.post("/events/{event_id}/upload", response_model=PhotoResponse, status_code=201)
async def upload_photo(
    event_id: str,
    file: UploadFile = File(...),
    uploader_name: str = Form(default="Guest"),
    user=Depends(get_current_user),
):
    """Upload a photo. Works for both authenticated users and guests via share link."""
    event = await events_collection.find_one({"_id": ObjectId(event_id)})
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    content = await file.read()
    error = validate_image_file(file.filename, len(content), settings.MAX_UPLOAD_SIZE, settings.ALLOWED_EXTENSIONS)
    if error:
        raise HTTPException(status_code=400, detail=error)

    filename = generate_unique_filename(file.filename)
    filepath = os.path.join(UPLOAD_DIR, filename)

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    with open(filepath, "wb") as f:
        f.write(content)

    doc = {
        "event_id": event_id,
        "filename": filename,
        "original_name": file.filename,
        "uploaded_by": str(user["_id"]) if user else None,
        "uploader_name": user["name"] if user else uploader_name,
        "likes": 0,
        "created_at": datetime.now(timezone.utc),
    }
    result = await photos_collection.insert_one(doc)

    return PhotoResponse(
        id=str(result.inserted_id),
        event_id=event_id,
        filename=filename,
        original_name=file.filename,
        uploaded_by=doc["uploaded_by"],
        uploader_name=doc["uploader_name"],
        likes=0,
        created_at=doc["created_at"],
    )


@router.post("/share/{share_hash}/upload", response_model=PhotoResponse, status_code=201)
async def upload_photo_via_share(
    share_hash: str,
    file: UploadFile = File(...),
    uploader_name: str = Form(default="Guest"),
):
    """Upload photo using a share link (no auth required)."""
    event = await events_collection.find_one({"share_hash": share_hash})
    if not event:
        raise HTTPException(status_code=404, detail="Invalid share link")

    content = await file.read()
    error = validate_image_file(file.filename, len(content), settings.MAX_UPLOAD_SIZE, settings.ALLOWED_EXTENSIONS)
    if error:
        raise HTTPException(status_code=400, detail=error)

    filename = generate_unique_filename(file.filename)
    filepath = os.path.join(UPLOAD_DIR, filename)

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    with open(filepath, "wb") as f:
        f.write(content)

    event_id = str(event["_id"])
    doc = {
        "event_id": event_id,
        "filename": filename,
        "original_name": file.filename,
        "uploaded_by": None,
        "uploader_name": uploader_name,
        "likes": 0,
        "created_at": datetime.now(timezone.utc),
    }
    result = await photos_collection.insert_one(doc)

    return PhotoResponse(
        id=str(result.inserted_id),
        event_id=event_id,
        filename=filename,
        original_name=file.filename,
        uploaded_by=None,
        uploader_name=uploader_name,
        likes=0,
        created_at=doc["created_at"],
    )


@router.get("/events/{event_id}/photos", response_model=list[PhotoResponse])
async def list_photos(event_id: str):
    photos = []
    cursor = photos_collection.find({"event_id": event_id}).sort("created_at", -1)
    async for doc in cursor:
        photos.append(PhotoResponse(
            id=str(doc["_id"]),
            event_id=doc["event_id"],
            filename=doc["filename"],
            original_name=doc["original_name"],
            uploaded_by=doc.get("uploaded_by"),
            uploader_name=doc.get("uploader_name", "Guest"),
            likes=doc.get("likes", 0),
            created_at=doc["created_at"],
        ))
    return photos


@router.delete("/photos/{photo_id}", status_code=204)
async def delete_photo(photo_id: str, user=Depends(require_auth)):
    photo = await photos_collection.find_one({"_id": ObjectId(photo_id)})
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")

    event = await events_collection.find_one({"_id": ObjectId(photo["event_id"])})
    if not event or event["organizer_id"] != str(user["_id"]):
        raise HTTPException(status_code=403, detail="Only the organizer can delete photos")

    filepath = os.path.join(UPLOAD_DIR, photo["filename"])
    if os.path.exists(filepath):
        os.remove(filepath)

    await comments_collection.delete_many({"photo_id": photo_id})
    await photos_collection.delete_one({"_id": ObjectId(photo_id)})


@router.post("/photos/{photo_id}/like")
async def like_photo(photo_id: str):
    photo = await photos_collection.find_one({"_id": ObjectId(photo_id)})
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")
    await photos_collection.update_one({"_id": ObjectId(photo_id)}, {"$inc": {"likes": 1}})
    return {"likes": photo.get("likes", 0) + 1}


@router.post("/photos/{photo_id}/comments", response_model=CommentResponse, status_code=201)
async def add_comment(photo_id: str, comment: CommentCreate):
    photo = await photos_collection.find_one({"_id": ObjectId(photo_id)})
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")

    doc = {
        "photo_id": photo_id,
        "text": comment.text,
        "author_name": comment.author_name,
        "created_at": datetime.now(timezone.utc),
    }
    result = await comments_collection.insert_one(doc)
    return CommentResponse(
        id=str(result.inserted_id),
        photo_id=photo_id,
        text=comment.text,
        author_name=comment.author_name,
        created_at=doc["created_at"],
    )


@router.get("/photos/{photo_id}/comments", response_model=list[CommentResponse])
async def list_comments(photo_id: str):
    comments = []
    cursor = comments_collection.find({"photo_id": photo_id}).sort("created_at", 1)
    async for doc in cursor:
        comments.append(CommentResponse(
            id=str(doc["_id"]),
            photo_id=doc["photo_id"],
            text=doc["text"],
            author_name=doc["author_name"],
            created_at=doc["created_at"],
        ))
    return comments
