from app.services.ingestion import allowed_file, clean_name, load_table, try_numeric
import pandas as pd
from io import BytesIO
from openpyxl import Workbook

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


def test_zip_codes_keep_leading_zeros():
    s = pd.Series(["00123", "00456"])
    assert try_numeric(s).equals(s)


def test_decimal_with_leading_zero_converts():
    result = try_numeric(pd.Series(["0.5", "100", "25"]))
    assert result.iloc[0] == 0.5


def test_allowed_file_types():
    assert allowed_file("sales.csv")
    assert allowed_file("Sales.XLSX")
    assert allowed_file("legacy.xls")
    assert not allowed_file("notes.txt")
    assert not allowed_file("macro.xlsm")
    assert not allowed_file("data.csv.exe")
    assert not allowed_file("sales")


def test_load_table_reads_csv():
    df = load_table(BytesIO(b'Sales $,Name\n"1,200",Ram\n'), "sales.csv")
    assert list(df.columns) == ["sales", "name"]
    assert df["sales"].iloc[0] == 1200


def test_load_table_reads_first_excel_sheet():
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["Sales $", "Name"])
    sheet.append(["1,200", "Ram"])
    buffer = BytesIO()
    workbook.save(buffer)
    buffer.seek(0)

    df = load_table(buffer, "sales.xlsx")
    assert list(df.columns) == ["sales", "name"]
    assert df["sales"].iloc[0] == 1200