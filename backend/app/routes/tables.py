import logging

from fastapi import APIRouter, Depends, HTTPException, Response

from app.services.auth import current_user, owns_dataset, unregister_dataset
from app.services.loader import drop_table
from app.services.sql import SCHEMA, valid_identifier

logger = logging.getLogger(__name__)
router = APIRouter()


@router.delete("/tables/{table}", status_code=204)
def delete_table(table: str, user: dict = Depends(current_user)):
    if not valid_identifier(table):
        raise HTTPException(status_code=400, detail="Bad table name")

    # Not-owned is reported as missing so table names don't leak across users.
    if not owns_dataset(user["id"], table):
        raise HTTPException(status_code=404, detail="Table not found")

    try:
        drop_table(SCHEMA, table)
        unregister_dataset(user["id"], table)
    except Exception:
        logger.exception("Failed to drop table %s.%s", SCHEMA, table)
        raise HTTPException(status_code=500, detail="Could not delete the dataset.")

    return Response(status_code=204)
