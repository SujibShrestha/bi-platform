from app.services.ingestion import clean_name


def test_basic():
    assert clean_name("Order Date ($)", 1) == "order_date"


def test_padded_spaces():
    assert clean_name("  Customer Name  ", 1) == "customer_name"

def test_empty_name():
    assert clean_name("$$$", 5) == "column_5"     # what should this be?


def test_starts_with_digit():
    assert clean_name("2024 Revenue", 4) == "column_4_2024_revenue"


def test_padded_spaces():
    assert clean_name("  Customer Name  ", 6) == "customer_name"