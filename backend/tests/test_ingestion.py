from app.services.ingestion import clean_name, try_numeric
import pandas as pd

def test_basic():
    assert clean_name("Order Date ($)", 1) == "order_date"


def test_padded_spaces():
    assert clean_name("  Customer Name  ", 1) == "customer_name"

def test_empty_name():
    assert clean_name("$$$", 5) == "col_5"     


def test_starts_with_digit():
    assert clean_name("2024 Revenue", 4) == "col_4_2024_revenue"


def test_padded_spaces():
    assert clean_name("  Customer Name  ", 6) == "customer_name"


def test_numeric_with_commas_and_missing():
    result = try_numeric(pd.Series(["100", "1,200", "N/A"]))
    assert result.iloc[0] == 100
    assert result.iloc[1] == 1200
    assert pd.isna(result.iloc[2])


def test_text_column_unchanged():
    s = pd.Series(["Ram", "Sita", "Hari"])
    assert try_numeric(s).equals(s)