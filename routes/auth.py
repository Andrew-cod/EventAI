from fastapi import APIRouter, HTTPException, status
from bson import ObjectId

from models.user import UserRegister, UserLogin, UserResponse, Token
from database import users_collection
from utils.auth import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/api", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=201)
async def register(user: UserRegister):
    existing = await users_collection.find_one({"email": user.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    doc = {
        "name": user.name,
        "email": user.email,
        "hashed_password": hash_password(user.password),
    }
    result = await users_collection.insert_one(doc)
    return UserResponse(id=str(result.inserted_id), name=user.name, email=user.email)


@router.post("/login", response_model=Token)
async def login(user: UserLogin):
    db_user = await users_collection.find_one({"email": user.email})
    if not db_user or not verify_password(user.password, db_user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token(data={"sub": str(db_user["_id"]), "name": db_user["name"]})
    return Token(access_token=token)
