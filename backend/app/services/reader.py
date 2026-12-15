from sqlalchemy import text

from app.db.session import direct_engine, reader_engine
from app.services.sql import (
    MAX_ROWS,
    STATEMENT_TIMEOUT_MS,
    valid_identifier,
)


def table_columns(schema: str, table: str) -> list[tuple[str, str]]:
    with direct_engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT column_name, data_type FROM information_schema.columns "
                "WHERE table_schema = :s AND table_name = :t ORDER BY ordinal_position"
            ),
            {"s": schema, "t": table},
        ).all()
    return [(name, dtype) for name, dtype in rows]


def sample_rows(schema: str, table: str, role: str, limit: int = 5) -> dict:
    # Schema/table/role are derived server-side, never from user input.
    return run_sql(f'SELECT * FROM "{schema}"."{table}" LIMIT {limit}', role)


def run_sql(sql: str, role: str) -> dict:
    # Queries run as the per-user role, so Postgres blocks other users' tables
    # even if the model is tricked into naming them.
    if not valid_identifier(role):
        raise ValueError("Bad reader role")
    wrapped = f"SELECT * FROM (\n{sql}\n) AS _q LIMIT {MAX_ROWS}"
    with reader_engine.connect() as conn:
        with conn.begin():
            conn.execute(text(f'SET LOCAL ROLE "{role}"'))
            conn.execute(text(f"SET LOCAL statement_timeout = {STATEMENT_TIMEOUT_MS}"))
            result = conn.execute(text(wrapped))
            columns = list(result.keys())
            rows = [list(row) for row in result]
    return {"columns": columns, "rows": rows}
