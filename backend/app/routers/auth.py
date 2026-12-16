from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from app.auth import USERS, check_password, create_token, get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    token: str
    username: str
    role: str
    name: str


@router.post("/login", response_model=LoginResponse)
def login(req: LoginRequest):
    u_key = (req.username or "").strip().lower()
    user_data = check_password(u_key, req.password)
    if not user_data:
        raise HTTPException(status_code=401, detail="Nume de utilizator sau parolă incorectă")

    token = create_token(u_key, user_data["role"])
    return LoginResponse(
        token=token,
        username=u_key,
        role=user_data["role"],
        name=user_data["name"],
    )


@router.get("/me")
def get_me(user: dict = Depends(get_current_user)):
    u_key = user.get("sub", "")
    info = USERS.get(u_key, {"name": u_key, "role": user.get("role", "tehnician")})
    return {
        "username": u_key,
        "role": user.get("role"),
        "name": info.get("name", u_key),
    }
