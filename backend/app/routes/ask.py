import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.services.ai import analyze
from app.services.auth import current_user
from app.services.chats import owns_dataset
from app.services.reader import sample_rows, table_columns
from app.services.sql import valid_identifier

logger = logging.getLogger(__name__)
router = APIRouter()


class AskRequest(BaseModel):
    table: str
    question: str = Field(min_length=1, max_length=1000)


@router.post("/ask")
def ask(req: AskRequest, user: dict = Depends(current_user)):
    if not valid_identifier(req.table):
        raise HTTPException(status_code=400, detail="Bad table name")

    # Not-owned is reported as missing so table names don't leak across users.
    if not owns_dataset(user["id"], req.table):
        raise HTTPException(status_code=404, detail="Table not found")

    columns = table_columns(req.table)
    if not columns:
        raise HTTPException(status_code=404, detail="Table not found")

    try:
        sample = sample_rows(req.table)
    except Exception as exc:
        logger.exception("Could not sample table %s", req.table)
        raise HTTPException(status_code=500, detail="Could not read the table.") from exc

    try:
        result = analyze(req.table, columns, sample, req.question)
    except RuntimeError as exc:
        logger.exception("Model call failed for table %s", req.table)
        raise HTTPException(status_code=503, detail=str(exc))

    return result
