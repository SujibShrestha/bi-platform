from fastapi import APIRouter, UploadFile, HTTPException
import pandas as pd
import re
import logging
logger = logging.getLogger(__name__)

from app.services.ingestion import  clean_dataframe, clean_name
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
def upload(file: UploadFile):
    filename = file.filename or ""
    if not filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are allowed.")

    try:
        df = clean_dataframe(pd.read_csv(file.file))
    except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError):
        raise HTTPException(status_code=400, detail="Could not read this file as a CSV.")

    base = table_name_from(filename)   # raises its own 400

    try:
        table = unique_table_name("ws_1", base)   # TODO: hardcoded workspace
        load_df(df, "ws_1", table)
    except Exception:
        logger.exception("Failed to store dataset %s", base)
        raise HTTPException(status_code=500, detail="Could not store the dataset.")

    return {"table": table, "rows": len(df), "columns": profile_dataframe(df)}