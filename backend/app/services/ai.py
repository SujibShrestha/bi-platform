from openai import OpenAI, OpenAIError

from app.core.config import settings

SYSTEM_PROMPT = """You write PostgreSQL SELECT queries for a BI tool.

Rules:
- Use only the table "ws_1"."{table}" and the columns listed in the user message.
- Return exactly one SELECT (or WITH ... SELECT) statement.
- No comments, no semicolons, no markdown, no explanation.
- Prefer simple, readable SQL: aggregates with GROUP BY for summaries, ORDER BY for rankings.
"""


def generate_sql(table: str, columns: list[tuple[str, str]], question: str) -> str:
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY is not set in the backend environment.")

    column_list = "\n".join(f"- {name} ({dtype})" for name, dtype in columns)
    client = OpenAI(api_key=settings.groq_api_key, base_url=settings.groq_base_url)
    try:
        response = client.chat.completions.create(
            model=settings.groq_model,
            temperature=0,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT.format(table=table)},
                {
                    "role": "user",
                    "content": f"Columns in ws_1.{table}:\n{column_list}\n\nQuestion: {question}",
                },
            ],
        )
    except OpenAIError as exc:
        raise RuntimeError(f"The model request failed: {exc}") from exc

    return response.choices[0].message.content or ""
