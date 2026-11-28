from app.db.session import direct_engine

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