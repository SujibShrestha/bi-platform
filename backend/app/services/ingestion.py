import re #removes symbol
import pandas as pd

def clean_name(name:str,position:int)->str:
    name = name.lower()
    name = re.sub(r"[^a-z0-9\s]", "", name)   # symbols out first
    name = name.strip()
    name = re.sub(r"\s+", "_", name)   
    if not name:
        name = f"column_{position}"
    if name[0].isdigit():
        name = f"column_{position}_{name}"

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

def load_csv(path:str):
    df = pd.read_csv(path)
    df.columns = clean_column_names(df.columns)
    return df

