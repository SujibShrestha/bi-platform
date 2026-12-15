import re

MAX_ROWS = 100
STATEMENT_TIMEOUT_MS = 10_000

_IDENTIFIER = re.compile(r"^[a-z_][a-z0-9_]*$")
_LEADING_COMMENTS = re.compile(r"\A(?:\s*(?:--[^\n]*\n|/\*.*?\*/))*", re.DOTALL)


def valid_identifier(name: str) -> bool:
    return _IDENTIFIER.fullmatch(name) is not None


def user_schema(user_id: int) -> str:
    """Each user's tables live in their own schema; nobody else can read it."""
    return f"u{int(user_id)}"


def user_role(user_id: int) -> str:
    """Read-only role the LLM query runs as; granted only that user's schema."""
    return f"u{int(user_id)}_r"


def prepare_sql(raw: str) -> str:
    """Normalise model output and reject anything that is not a single SELECT."""
    sql = _LEADING_COMMENTS.sub("", raw.strip()).strip()
    if sql.startswith("```"):  # models often wrap SQL in markdown fences
        sql = re.sub(r"^```[a-zA-Z]*\s*", "", sql)
        sql = re.sub(r"\s*```$", "", sql)
        sql = sql.strip()

    sql = sql.rstrip(";").strip()
    if not sql:
        raise ValueError("The model returned an empty query.")
    if ";" in sql:
        raise ValueError("Only one statement is allowed.")
    if not re.match(r"(?is)^(?:select|with)\b", sql):
        raise ValueError("Only SELECT queries are generated.")

    return sql
