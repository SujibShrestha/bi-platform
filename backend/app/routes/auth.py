from fastapi import APIRouter, Depends, Response
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

from app.services.auth import (
    authenticate,
    bearer,
    create_session,
    create_user,
    current_user,
    delete_session,
)

router = APIRouter()


class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=200)


def session_response(user: dict) -> dict:
    return {"token": create_session(user["id"]), "email": user["email"]}


@router.post("/register", status_code=201)
def register(req: Credentials):
    return session_response(create_user(req.email, req.password))


@router.post("/login")
def login(req: Credentials):
    return session_response(authenticate(req.email, req.password))


@router.post("/logout", status_code=204)
def logout(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    user: dict = Depends(current_user),
):
    # current_user has already proved the token is valid.
    delete_session(credentials.credentials)
    return Response(status_code=204)
