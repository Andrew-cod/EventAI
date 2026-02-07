from fastapi import APIRouter, Request, Depends
from fastapi.templating import Jinja2Templates
from bson import ObjectId

from database import events_collection, photos_collection
from utils.auth import get_current_user

router = APIRouter(tags=["Pages"])
templates = Jinja2Templates(directory="templates")


@router.get("/")
async def home(request: Request, user=Depends(get_current_user)):
    if user:
        return templates.TemplateResponse("dashboard.html", {"request": request, "user": user})
    return templates.TemplateResponse("login.html", {"request": request})


@router.get("/login")
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


@router.get("/register")
async def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})


@router.get("/dashboard")
async def dashboard(request: Request, user=Depends(get_current_user)):
    if not user:
        return templates.TemplateResponse("login.html", {"request": request, "error": "Please login first"})
    return templates.TemplateResponse("dashboard.html", {"request": request, "user": user})


@router.get("/events/new")
async def new_event_page(request: Request, user=Depends(get_current_user)):
    if not user:
        return templates.TemplateResponse("login.html", {"request": request, "error": "Please login first"})
    return templates.TemplateResponse("event_form.html", {"request": request, "user": user, "event": None})


@router.get("/events/{event_id}/edit")
async def edit_event_page(request: Request, event_id: str, user=Depends(get_current_user)):
    if not user:
        return templates.TemplateResponse("login.html", {"request": request, "error": "Please login first"})
    event = await events_collection.find_one({"_id": ObjectId(event_id)})
    if not event or event["organizer_id"] != str(user["_id"]):
        return templates.TemplateResponse("dashboard.html", {"request": request, "user": user, "error": "Event not found"})
    event["id"] = str(event["_id"])
    return templates.TemplateResponse("event_form.html", {"request": request, "user": user, "event": event})


@router.get("/events/{event_id}/view")
async def view_event_page(request: Request, event_id: str, user=Depends(get_current_user)):
    if not user:
        return templates.TemplateResponse("login.html", {"request": request, "error": "Please login first"})
    event = await events_collection.find_one({"_id": ObjectId(event_id)})
    if not event or event["organizer_id"] != str(user["_id"]):
        return templates.TemplateResponse("dashboard.html", {"request": request, "user": user, "error": "Event not found"})
    event["id"] = str(event["_id"])

    photos = []
    cursor = photos_collection.find({"event_id": event_id}).sort("created_at", -1)
    async for doc in cursor:
        doc["id"] = str(doc["_id"])
        photos.append(doc)

    return templates.TemplateResponse("event_detail.html", {
        "request": request, "user": user, "event": event, "photos": photos,
    })


@router.get("/share/{share_hash}")
async def public_upload_page(request: Request, share_hash: str):
    event = await events_collection.find_one({"share_hash": share_hash})
    if not event:
        return templates.TemplateResponse("error.html", {"request": request, "message": "Invalid or expired share link"})
    event["id"] = str(event["_id"])

    photos = []
    cursor = photos_collection.find({"event_id": str(event["_id"])}).sort("created_at", -1)
    async for doc in cursor:
        doc["id"] = str(doc["_id"])
        photos.append(doc)

    return templates.TemplateResponse("public_upload.html", {
        "request": request, "event": event, "photos": photos, "share_hash": share_hash,
    })
