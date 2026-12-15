import logging

from fastapi import APIRouter, Depends, HTTPException, Response

from app.services.auth import current_user
from app.services.chats import chat_dataset, create_chat, delete_chat, list_chats
from app.services.loader import drop_table
from app.services.sql import user_schema

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/chats")
def get_chats(user: dict = Depends(current_user)):
    return list_chats(user["id"])


@router.post("/chats", status_code=201)
def post_chat(user: dict = Depends(current_user)):
    return create_chat(user["id"])


@router.delete("/chats/{chat_id}", status_code=204)
def remove_chat(chat_id: int, user: dict = Depends(current_user)):
    chat = chat_dataset(user["id"], chat_id)
    if chat is None:
        raise HTTPException(status_code=404, detail="Chat not found")

    if chat.table_name:
        schema = user_schema(user["id"])
        try:
            drop_table(schema, chat.table_name)
        except Exception:
            logger.exception("Failed to drop table %s.%s", schema, chat.table_name)
            raise HTTPException(status_code=500, detail="Could not delete the dataset.")

    delete_chat(user["id"], chat_id)
    return Response(status_code=204)
