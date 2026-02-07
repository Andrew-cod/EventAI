import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from database import create_indexes
from routes.auth import router as auth_router
from routes.events import router as events_router
from routes.photos import router as photos_router
from routes.pages import router as pages_router

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


@asynccontextmanager
async def lifespan(app: FastAPI):
    os.makedirs(os.path.join(BASE_DIR, "static", "uploads"), exist_ok=True)
    await create_indexes()
    yield


app = FastAPI(
    title="EventAI",
    description="Event management platform with photo sharing",
    version="1.0.0",
    lifespan=lifespan,
)

# Static files
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

# API routes
app.include_router(auth_router)
app.include_router(events_router)
app.include_router(photos_router)

# Page routes (must be last — catch-all patterns)
app.include_router(pages_router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
