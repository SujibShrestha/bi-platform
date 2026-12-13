import logging

from fastapi import APIRouter, HTTPException, Response

from app.services.loader import drop_table
from app.services.sql import SCHEMA, valid_identifier

logger = logging.getLogger(__name__)
router = APIRouter()


@router.delete("/tables/{table}", status_code=204)
def delete_table(table: str):
    if not valid_identifier(table):
        raise HTTPException(status_code=400, detail="Bad table name")

    try:
        drop_table(SCHEMA, table)
    except Exception:
        logger.exception("Failed to drop table %s.%s", SCHEMA, table)
        raise HTTPException(status_code=500, detail="Could not delete the dataset.")

    return Response(status_code=204)
