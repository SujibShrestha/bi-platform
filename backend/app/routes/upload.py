from fastapi import APIRouter, UploadFile, HTTPException
import pandas as pd
import re

from app.services.ingestion import clean_column_names, clean_dataframe, try_numeric, clean_name
from app.services.loader import load_df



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
async def upload(file: UploadFile):
    if file.content_type != "text/csv":
        raise HTTPException(status_code=400, detail="Invalid file type. Only CSV files are allowed.")

    try:
        df = clean_dataframe(pd.read_csv(file.file))

        table = table_name_from(file.filename)
        return {"table": table, "rows": len(df), "columns": list(df.columns)}

    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error reading CSV file: {str(e)}")