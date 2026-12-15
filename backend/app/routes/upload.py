from fastapi import APIRouter, UploadFile, HTTPException, Depends, Form
import pandas as pd
import re
import logging
import zipfile
from xlrd.biffh import XLRDError
logger = logging.getLogger(__name__)

from app.services.auth import current_user
from app.services.chats import chat_dataset, register_dataset
from app.services.ingestion import allowed_file, load_table, clean_name
from app.services.loader import load_df, unique_table_name
from app.services.profiler import profile_dataframe
from app.services.sql import user_role, user_schema

router = APIRouter()

def table_name_from(filename: str | None) -> str:
    if not filename:
        raise HTTPException(status_code=400, detail="Missing filename")
    stem = filename.rsplit(".", 1)[0]          # "sales 2024.csv" -> "sales 2024"
    name = clean_name(stem, 1)                 # -> "sales_2024"
    if not re.fullmatch(r"[a-z_][a-z0-9_]*", name):
        raise HTTPException(status_code=400, detail="Bad filename")
    return name

def chat_title_from(filename: str) -> str:
    stem = filename.rsplit(".", 1)[0]
    title = re.sub(r"[_\s]+", " ", stem).strip()
    return title[:80] or "New chat"

@router.post("/upload")
def upload(
    file: UploadFile,
    chat_id: int = Form(...),
    user: dict = Depends(current_user),
):
    filename = file.filename or ""
    if not allowed_file(filename):
        raise HTTPException(
            status_code=400,
            detail="Only .csv, .xlsx, or .xls files are allowed.",
        )

    chat = chat_dataset(user["id"], chat_id)
    if chat is None:
        raise HTTPException(status_code=404, detail="Chat not found")
    if chat.table_name:
        raise HTTPException(status_code=409, detail="This chat already has a file.")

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
    title = chat_title_from(filename)
    profile = profile_dataframe(df)
    schema = user_schema(user["id"])
    role = user_role(user["id"])

    try:
        table = unique_table_name(schema, base)
        load_df(df, schema, table, role)
        register_dataset(user["id"], chat_id, table, len(df), profile, title)
    except Exception:
        logger.exception("Failed to store dataset %s", base)
        raise HTTPException(status_code=500, detail="Could not store the dataset.")

    return {
        "schema": schema,
        "table": table,
        "title": title,
        "rows": len(df),
        "columns": profile,
    }
