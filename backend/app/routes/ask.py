import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.ai import analyze
from app.services.reader import sample_rows, table_columns
from app.services.sql import valid_identifier

logger = logging.getLogger(__name__)
router = APIRouter()


class AskRequest(BaseModel):
    table: str
    question: str = Field(min_length=1, max_length=1000)


@router.post("/ask")
def ask(req: AskRequest):
    if not valid_identifier(req.table):
        raise HTTPException(status_code=400, detail="Bad table name")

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
