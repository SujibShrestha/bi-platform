from fastapi import APIRouter, HTTPException, Query

from app.services.reader import preview_rows
from app.services.sql import valid_identifier

router = APIRouter()


@router.get("/tables/{table}/rows")
def table_rows(table: str, limit: int = Query(50, ge=1, le=200)):
    if not valid_identifier(table):
        raise HTTPException(status_code=400, detail="Bad table name")

    data = preview_rows(table, limit)
    if data is None:
        raise HTTPException(status_code=404, detail="Table not found")
    return data
