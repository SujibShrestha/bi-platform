from sqlalchemy import text

from app.db.session import reader_engine
from app.services.sql import MAX_ROWS, SCHEMA, STATEMENT_TIMEOUT_MS


def table_columns(table: str) -> list[tuple[str, str]]:
    with reader_engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT column_name, data_type FROM information_schema.columns "
                "WHERE table_schema = :s AND table_name = :t ORDER BY ordinal_position"
            ),
            {"s": SCHEMA, "t": table},
        ).all()
    return [(name, dtype) for name, dtype in rows]


def sample_rows(table: str, limit: int = 5) -> dict:
    # Table name is validated by the caller; limit is an internal constant.
    return run_sql(f'SELECT * FROM "{SCHEMA}"."{table}" LIMIT {limit}')


def run_sql(sql: str) -> dict:
    # The row cap and timeout are enforced here, not trusted to the model.
    wrapped = f"SELECT * FROM (\n{sql}\n) AS _q LIMIT {MAX_ROWS}"
    with reader_engine.connect() as conn:
        with conn.begin():
            conn.execute(text(f"SET LOCAL statement_timeout = {STATEMENT_TIMEOUT_MS}"))
            result = conn.execute(text(wrapped))
            columns = list(result.keys())
            rows = [list(row) for row in result]
    return {"columns": columns, "rows": rows}
