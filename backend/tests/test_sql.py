import pytest

from app.services.sql import prepare_sql, user_role, user_schema, valid_identifier


def test_accepts_generated_names():
    assert valid_identifier("sales_2024")
    assert valid_identifier("_col")


def test_rejects_sql_injection_attempts():
    assert not valid_identifier('raw"; DROP TABLE ws_1.sales; --')
    assert not valid_identifier('"sales"')
    assert not valid_identifier("sales;delete")
    assert not valid_identifier("Sales")
    assert not valid_identifier("")


def test_prepare_sql_strips_fences_and_trailing_semicolon():
    assert prepare_sql("```sql\nSELECT 1;\n```") == "SELECT 1"
    assert prepare_sql("  SELECT 1;  ") == "SELECT 1"


def test_prepare_sql_accepts_cte_and_comments():
    assert prepare_sql("-- top months\nWITH t AS (SELECT 1) SELECT * FROM t").startswith("WITH")


def test_prepare_sql_rejects_multiple_statements():
    with pytest.raises(ValueError):
        prepare_sql("SELECT 1; DROP TABLE ws_1.sales")


def test_prepare_sql_rejects_writes():
    with pytest.raises(ValueError):
        prepare_sql("DELETE FROM ws_1.sales")
    with pytest.raises(ValueError):
        prepare_sql("")


def test_prepare_sql_rejects_comment_only_output():
    with pytest.raises(ValueError):
        prepare_sql("-- sorry, I cannot help with that")


def test_user_storage_names_are_derived_from_the_user_id():
    assert user_schema(7) == "u7"
    assert user_role(7) == "u7_r"

