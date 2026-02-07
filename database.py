from motor.motor_asyncio import AsyncIOMotorClient
from config import get_settings

settings = get_settings()

client = AsyncIOMotorClient(settings.MONGODB_URL)
db = client[settings.DATABASE_NAME]

# Collections
users_collection = db["users"]
events_collection = db["events"]
photos_collection = db["photos"]
comments_collection = db["comments"]


async def create_indexes():
    """Create database indexes on startup."""
    await users_collection.create_index("email", unique=True)
    await events_collection.create_index("organizer_id")
    await events_collection.create_index("share_hash", unique=True)
    await photos_collection.create_index("event_id")
    await comments_collection.create_index("photo_id")
