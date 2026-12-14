import re #removes symbol
from pathlib import Path

import pandas as pd

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}


def allowed_file(filename: str) -> bool:
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS

def clean_name(name:str,position:int)->str:
    name = name.lower()
    name = re.sub(r"[^a-z0-9\s]", "", name)   # symbols out first
    name = name.strip()
    name = re.sub(r"\s+", "_", name)   
    if not name:
        name = f"col_{position}"
    if name[0].isdigit():
        name = f"col_{position}_{name}"

    return name

def clean_column_names(columns) -> list[str]:
    seen = set()
    result = []
    for position, col in enumerate(columns, start=1):
        base = clean_name(str(col), position)
        name = base
        n = 2
        while name in seen:          # collision: sales, sales_2, sales_3
            name = f"{base}_{n}"
            n += 1
        seen.add(name)
        result.append(name)
    return result



THRESHOLD = 0.9  # at least 90% of non-missing values must parse as numbers
MISSING = {"", "n/a", "na", "null", "none", "-", "nan"}


def try_numeric(series: pd.Series) -> pd.Series:
    # Already numeric: nothing to do
    if pd.api.types.is_numeric_dtype(series):
        return series

    # Work on a copy as text. `series` itself is never modified.
    text = series.astype("string").str.strip()

    # Placeholders like "N/A" count as missing, not as bad values
    text = text.mask(text.str.lower().isin(MISSING))

    if text.dropna().str.match(r"^0\d").any():
        return series

    present = text.notna().sum()          # values that are really there
    if present == 0:
        return series

    cleaned = text.str.replace(r"[$,%]", "", regex=True)
    numeric = pd.to_numeric(cleaned, errors="coerce")
    converted = numeric.notna().sum()     # values that parsed

    if converted / present >= THRESHOLD:
        return numeric.astype("float64")
    return series

def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = clean_column_names(df.columns)
    for col in df.columns:
        df[col] = try_numeric(df[col])
    return df


def load_csv(path: str) -> pd.DataFrame:
    return clean_dataframe(pd.read_csv(path))


def load_table(file, filename: str) -> pd.DataFrame:
    # shortcut: only the first sheet of a workbook is imported
    if Path(filename).suffix.lower() == ".csv":
        return clean_dataframe(pd.read_csv(file))
    return clean_dataframe(pd.read_excel(file, sheet_name=0))