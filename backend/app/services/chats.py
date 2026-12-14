import json

from sqlalchemy import text

from app.db.session import direct_engine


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
    user_id: int, chat_id: int, table: str, rows: int, columns: list[dict]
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
            {"t": table, "c": chat_id, "u": user_id},
        )


def owns_dataset(user_id: int, table: str) -> bool:
    with direct_engine.connect() as conn:
        row = conn.execute(
            text("SELECT 1 FROM app_datasets WHERE table_name = :t AND user_id = :u"),
            {"t": table, "u": user_id},
        ).first()
    return row is not None


def delete_chat(user_id: int, chat_id: int) -> None:
    with direct_engine.begin() as conn:
        conn.execute(
            text("DELETE FROM app_chats WHERE id = :c AND user_id = :u"),
            {"c": chat_id, "u": user_id},
        )
