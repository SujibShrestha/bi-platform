from app.db.session import direct_engine
from sqlalchemy import text

def pg_type(dtype)->str:
    if dtype == "int64":
        return "bigint"
    if dtype == "float64":
        return "double precision"
    if dtype == "bool":
        return "boolean"
    if dtype == "datetime64[ns]":
        return "timestamp"
    return "text"


def create_table_sql(schema: str, table: str, df) -> str:
    cols = ", ".join(f'"{c}" {pg_type(t)}' for c, t in df.dtypes.items())
    return f'CREATE TABLE "{schema}"."{table}" ({cols})'

def load_df(df, schema: str, table: str):
    raw = direct_engine.raw_connection()
    rows_df = df.astype(object).where(df.notna(), None)
    try:
        with raw.cursor() as cur:
            cur.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
            cur.execute(create_table_sql(schema, table, df))
            with cur.copy(f'COPY "{schema}"."{table}" FROM STDIN') as copy:
                for row in rows_df.itertuples(index=False, name=None):
                    copy.write_row(row)
            cur.execute(f'GRANT USAGE ON SCHEMA "{schema}" TO llm_reader')
            cur.execute(f'GRANT SELECT ON "{schema}"."{table}" TO llm_reader')
        raw.commit()
    except Exception:
        raw.rollback()
        raise
    finally:
        raw.close()

def table_exists(schema: str, table: str) -> bool:
    with direct_engine.connect() as conn:
        row = conn.execute(
            text("SELECT 1 FROM information_schema.tables "
                 "WHERE table_schema = :s AND table_name = :t"),
            {"s": schema, "t": table},
        ).first()
    return row is not None

def unique_table_name(schema: str, table: str) -> str:
    if not table_exists(schema, table):
        return table
    for n in range(2, 1000):
        candidate = f"{table}_{n}"
        if not table_exists(schema, candidate):
            return candidate
    raise RuntimeError(f"Could not find unique name for {schema}.{table}")


def drop_table(schema: str, table: str) -> None:
    with direct_engine.begin() as conn:
        conn.execute(text(f'DROP TABLE IF EXISTS "{schema}"."{table}"'))