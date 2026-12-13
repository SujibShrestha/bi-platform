import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.ai import generate_sql
from app.services.reader import run_sql, table_columns
from app.services.sql import prepare_sql, valid_identifier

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
        sql = prepare_sql(generate_sql(req.table, columns, req.question))
    except RuntimeError as exc:  # missing API key
        raise HTTPException(status_code=503, detail=str(exc))
    except ValueError as exc:  # model output is not a usable SELECT
        raise HTTPException(status_code=400, detail=str(exc))

    try:
        result = run_sql(sql)
    except Exception:
        logger.exception("Generated query failed for table %s: %s", req.table, sql)
        raise HTTPException(
            status_code=400,
            detail="The generated query failed. Try rephrasing the question.",
        )

    return {"sql": sql, **result}
