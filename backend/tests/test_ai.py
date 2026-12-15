import json
from types import SimpleNamespace

from app.services import ai


class FakeCompletions:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self.responses.pop(0)


def client_with(*responses):
    completions = FakeCompletions(responses)
    return SimpleNamespace(chat=SimpleNamespace(completions=completions)), completions


def tool_response(sql, call_id="call_1"):
    message = SimpleNamespace(
        content=None,
        tool_calls=[
            SimpleNamespace(
                id=call_id,
                function=SimpleNamespace(
                    name="run_sql", arguments=json.dumps({"sql": sql})
                ),
            )
        ],
    )
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def text_response(text):
    message = SimpleNamespace(content=text, tool_calls=None)
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


COLUMNS = [("customer", "text"), ("total", "integer")]
SAMPLE = {"columns": ["customer", "total"], "rows": [["Sita", 1200]]}


def test_runs_sql_as_a_tool_and_returns_rows(monkeypatch):
    monkeypatch.setattr(ai.settings, "groq_api_key", "test")
    client, completions = client_with(
        tool_response("SELECT customer, total FROM ws_1.sales"),
        text_response("Sita leads."),
    )
    monkeypatch.setattr(ai, "_make_client", lambda: client)
    executed = []
    monkeypatch.setattr(
        ai,
        "run_sql",
        lambda sql, role: executed.append((sql, role))
        or {"columns": ["customer", "total"], "rows": [["Sita", 1200]]},
    )

    result = ai.analyze("u1", "sales", "u1_r", COLUMNS, SAMPLE, "who leads?")

    assert executed == [("SELECT customer, total FROM ws_1.sales", "u1_r")]
    assert result["answer"] == "Sita leads."
    assert result["sql"] == "SELECT customer, total FROM ws_1.sales"
    assert result["rows"] == [["Sita", 1200]]

    tool_messages = [
        message for message in completions.calls[1]["messages"] if message["role"] == "tool"
    ]
    assert len(tool_messages) == 1
    assert json.loads(tool_messages[0]["content"])["rows"] == [["Sita", 1200]]


def test_answers_without_sql_when_no_data_is_needed(monkeypatch):
    monkeypatch.setattr(ai.settings, "groq_api_key", "test")
    client, completions = client_with(
        text_response("This dataset lists customers and their totals.")
    )
    monkeypatch.setattr(ai, "_make_client", lambda: client)
    monkeypatch.setattr(
        ai, "run_sql", lambda sql, role: (_ for _ in ()).throw(AssertionError(sql))
    )

    result = ai.analyze("u1", "sales", "u1_r", COLUMNS, SAMPLE, "what is this data about?")

    assert result["answer"] == "This dataset lists customers and their totals."
    assert result["sql"] is None
    assert result["rows"] == []
    assert len(completions.calls) == 1
    system = completions.calls[0]["messages"][0]["content"]
    assert '"u1"."sales"' in system
    assert "customer (text)" in system
    assert "Sita" in system


def test_returns_guard_error_to_the_model_instead_of_running_it(monkeypatch):
    monkeypatch.setattr(ai.settings, "groq_api_key", "test")
    client, completions = client_with(
        tool_response("DELETE FROM ws_1.sales"),
        text_response("I could not query that."),
    )
    monkeypatch.setattr(ai, "_make_client", lambda: client)
    monkeypatch.setattr(ai, "run_sql", lambda sql, role: (_ for _ in ()).throw(AssertionError(sql)))

    result = ai.analyze("u1", "sales", "u1_r", COLUMNS, SAMPLE, "delete everything")

    assert result["sql"] is None
    tool_messages = [
        message for message in completions.calls[1]["messages"] if message["role"] == "tool"
    ]
    assert len(tool_messages) == 1
    assert "Could not use that SQL" in json.loads(tool_messages[0]["content"])["error"]


def test_forces_a_written_answer_after_too_many_tool_rounds(monkeypatch):
    monkeypatch.setattr(ai.settings, "groq_api_key", "test")
    responses = [
        tool_response("SELECT 1" + " " * round, call_id=f"call_{round}")
        for round in range(ai.MAX_TOOL_ROUNDS)
    ]
    responses.append(text_response("Here is the summary."))
    client, completions = client_with(*responses)
    monkeypatch.setattr(ai, "_make_client", lambda: client)
    monkeypatch.setattr(ai, "run_sql", lambda sql, role: {"columns": ["x"], "rows": [[1]]})

    result = ai.analyze("u1", "sales", "u1_r", COLUMNS, SAMPLE, "loop please")

    assert result["answer"] == "Here is the summary."
    assert result["sql"] == "SELECT 1"
    assert "tools" not in completions.calls[-1]
