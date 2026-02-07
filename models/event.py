from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum


class EventType(str, Enum):
    WEDDING = "Wedding"
    BIRTHDAY = "Birthday"
    BAPTISM = "Baptism"
    CORPORATE = "Corporate"
    CONCERT = "Concert"
    CONFERENCE = "Conference"
    PARTY = "Party"
    OTHER = "Other"


class EventCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    event_type: EventType
    date_time: datetime
    location: str = Field(..., min_length=2, max_length=300)
    description: Optional[str] = None


class EventUpdate(BaseModel):
    name: Optional[str] = None
    event_type: Optional[EventType] = None
    date_time: Optional[datetime] = None
    location: Optional[str] = None
    description: Optional[str] = None


class EventResponse(BaseModel):
    id: str
    name: str
    event_type: str
    date_time: datetime
    location: str
    description: Optional[str] = None
    organizer_id: str
    organizer_name: str
    share_hash: str
    photo_count: int = 0
    created_at: datetime
