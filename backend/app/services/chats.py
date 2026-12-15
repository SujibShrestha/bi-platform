import json

from sqlalchemy import text

from app.db.session import direct_engine
from app.services.sql import user_role, user_schema, valid_identifier


def list_chats(user_id: int) -> list[dict]:
    with direct_engine.connect() as conn:
        chats = conn.execute(
            text(
                "SELECT id, title FROM app_chats WHERE user_id = :u "
                "ORDER BY created_at DESC, id DESC"
            ),
            {"u": user_id},
        ).all()
        datasets = conn.execute(
            text(
                "SELECT chat_id, table_name, row_count, column_profile "
                "FROM app_datasets WHERE user_id = :u AND chat_id IS NOT NULL"
            ),
            {"u": user_id},
        ).all()

    by_chat = {
        row.chat_id: {
            "schema": user_schema(user_id),
            "table": row.table_name,
            "rows": row.row_count or 0,
            "columns": row.column_profile or [],
        }
        for row in datasets
    }
    return [
        {"id": chat.id, "title": chat.title, "dataset": by_chat.get(chat.id)}
        for chat in chats
    ]


def create_chat(user_id: int) -> dict:
    with direct_engine.begin() as conn:
        row = conn.execute(
            text("INSERT INTO app_chats (user_id) VALUES (:u) RETURNING id, title"),
            {"u": user_id},
        ).one()
    return {"id": row.id, "title": row.title, "dataset": None}


def chat_dataset(user_id: int, chat_id: int):
    with direct_engine.connect() as conn:
        return conn.execute(
            text(
                "SELECT c.id, c.title, d.table_name FROM app_chats c "
                "LEFT JOIN app_datasets d ON d.chat_id = c.id "
                "WHERE c.id = :c AND c.user_id = :u"
            ),
            {"c": chat_id, "u": user_id},
        ).first()


def register_dataset(
    user_id: int,
    chat_id: int,
    table: str,
    rows: int,
    columns: list[dict],
    title: str,
) -> None:
    with direct_engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO app_datasets "
                "(table_name, user_id, chat_id, row_count, column_profile) "
                "VALUES (:t, :u, :c, :r, CAST(:cols AS jsonb))"
            ),
            {
                "t": table,
                "u": user_id,
                "c": chat_id,
                "r": rows,
                "cols": json.dumps(columns),
            },
        )
        conn.execute(
            text(
                "UPDATE app_chats SET title = :t WHERE id = :c AND user_id = :u"
            ),
            {"t": title, "c": chat_id, "u": user_id},
        )


def delete_chat(user_id: int, chat_id: int) -> None:
    with direct_engine.begin() as conn:
        conn.execute(
            text("DELETE FROM app_chats WHERE id = :c AND user_id = :u"),
            {"c": chat_id, "u": user_id},
        )


def _ensure_reader_role(conn, role: str) -> None:
    exists = conn.execute(
        text("SELECT 1 FROM pg_roles WHERE rolname = :r"), {"r": role}
    ).first()
    if not exists:
        conn.execute(text(f'CREATE ROLE "{role}" NOLOGIN'))
    conn.execute(text(f'GRANT "{role}" TO llm_reader'))


def migrate_storage() -> None:
    """One-time, idempotent upgrade to per-user schemas/roles."""
    with direct_engine.begin() as conn:
        conn.execute(
            text("ALTER TABLE app_datasets ADD COLUMN IF NOT EXISTS id BIGSERIAL")
        )
        conn.execute(
            text(
                """
                DO $$ BEGIN
                    IF NOT EXISTS (
                        SELECT 1 FROM pg_constraint
                        WHERE conrelid = 'app_datasets'::regclass
                          AND contype = 'p'
                          AND pg_get_constraintdef(oid) LIKE '%(id)%'
                    ) THEN
                        ALTER TABLE app_datasets
                            DROP CONSTRAINT IF EXISTS app_datasets_pkey;
                        ALTER TABLE app_datasets ADD PRIMARY KEY (id);
                    END IF;
                END $$;
                """
            )
        )

        # Move datasets that predate per-user isolation out of shared ws_1.
        old = conn.execute(
            text(
                "SELECT d.table_name, d.user_id FROM app_datasets d "
                "JOIN information_schema.tables t "
                "ON t.table_schema = 'ws_1' AND t.table_name = d.table_name"
            )
        ).all()
        for row in old:
            if not valid_identifier(row.table_name):
                continue
            schema = user_schema(row.user_id)
            role = user_role(row.user_id)
            conn.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{schema}"'))
            conn.execute(
                text(f'ALTER TABLE "ws_1"."{row.table_name}" SET SCHEMA "{schema}"')
            )
            _ensure_reader_role(conn, role)
            conn.execute(text(f'GRANT USAGE ON SCHEMA "{schema}" TO "{role}"'))
            conn.execute(
                text(f'GRANT SELECT ON "{schema}"."{row.table_name}" TO "{role}"')
            )

        # The shared schema is now only legacy data; nobody should read it.
        if conn.execute(
            text("SELECT 1 FROM pg_namespace WHERE nspname = 'ws_1'")
        ).first():
            conn.execute(text("REVOKE USAGE ON SCHEMA ws_1 FROM llm_reader"))
            conn.execute(
                text("REVOKE SELECT ON ALL TABLES IN SCHEMA ws_1 FROM llm_reader")
            )
