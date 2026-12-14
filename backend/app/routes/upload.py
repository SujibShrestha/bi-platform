from fastapi import APIRouter, UploadFile, HTTPException, Depends
import pandas as pd
import re
import logging
import zipfile
from xlrd.biffh import XLRDError
logger = logging.getLogger(__name__)

from app.services.auth import current_user, register_dataset
from app.services.ingestion import allowed_file, load_table, clean_name
from app.services.loader import load_df, unique_table_name
from app.services.profiler import profile_dataframe

router = APIRouter()

def table_name_from(filename: str | None) -> str:
    if not filename:
        raise HTTPException(status_code=400, detail="Missing filename")
    stem = filename.rsplit(".", 1)[0]          # "sales 2024.csv" -> "sales 2024"
    name = clean_name(stem, 1)                 # -> "sales_2024"
    if not re.fullmatch(r"[a-z_][a-z0-9_]*", name):
        raise HTTPException(status_code=400, detail="Bad filename")
    return name

@router.post("/upload")
def upload(file: UploadFile, user: dict = Depends(current_user)):
    filename = file.filename or ""
    if not allowed_file(filename):
        raise HTTPException(
            status_code=400,
            detail="Only .csv, .xlsx, or .xls files are allowed.",
        )

    try:
        df = load_table(file.file, filename)
    except (
        pd.errors.EmptyDataError,
        pd.errors.ParserError,
        UnicodeDecodeError,
        ValueError,
        OSError,
        zipfile.BadZipFile,
        XLRDError,
    ):
        raise HTTPException(status_code=400, detail="Could not read this file as a spreadsheet.")

    base = table_name_from(filename)   # raises its own 400

    try:
        table = unique_table_name("ws_1", base)   # TODO: hardcoded workspace
        load_df(df, "ws_1", table)
        register_dataset(user["id"], table)
    except Exception:
        logger.exception("Failed to store dataset %s", base)
        raise HTTPException(status_code=500, detail="Could not store the dataset.")

    return {"table": table, "rows": len(df), "columns": profile_dataframe(df)}
