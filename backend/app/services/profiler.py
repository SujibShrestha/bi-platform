import pandas as pd
from app.services.loader import pg_type


def profile_column(series: pd.Series) -> dict:
    min_val = None
    max_val = None

    # min/max only make sense for numbers
    if pd.api.types.is_numeric_dtype(series) and series.notna().any():
        min_val = float(series.min())   # float() makes it JSON-safe
        max_val = float(series.max())

    return {
        "name": series.name,
        "type": pg_type(series.dtype),
        "nulls": int(series.isna().sum()),
        "distinct": int(series.nunique()),
        "min": min_val,
        "max": max_val,
    }


def profile_dataframe(df: pd.DataFrame) -> list[dict]:
    return [profile_column(df[col]) for col in df.columns]