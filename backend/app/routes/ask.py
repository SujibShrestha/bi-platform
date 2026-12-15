import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.services.ai import analyze
from app.services.auth import current_user
from app.services.chats import chat_dataset
from app.services.reader import sample_rows, table_columns
from app.services.sql import user_role, user_schema

logger = logging.getLogger(__name__)
router = APIRouter()


class AskRequest(BaseModel):
    chat_id: int
    question: str = Field(min_length=1, max_length=1000)


@router.post("/ask")
def ask(req: AskRequest, user: dict = Depends(current_user)):
    # The table comes from the chat, not the client, so a user can only ask
    # about their own data.
    chat = chat_dataset(user["id"], req.chat_id)
    if chat is None or chat.table_name is None:
        raise HTTPException(status_code=404, detail="This chat has no data.")

    schema = user_schema(user["id"])
    role = user_role(user["id"])
    columns = table_columns(schema, chat.table_name)
    if not columns:
        raise HTTPException(status_code=404, detail="Table not found")

    try:
        sample = sample_rows(schema, chat.table_name, role)
    except Exception as exc:
        logger.exception("Could not sample %s.%s", schema, chat.table_name)
        raise HTTPException(status_code=500, detail="Could not read the table.") from exc

    try:
        result = analyze(schema, chat.table_name, role, columns, sample, req.question)
    except RuntimeError as exc:
        logger.exception("Model call failed for %s.%s", schema, chat.table_name)
        raise HTTPException(status_code=503, detail=str(exc))

    return result
