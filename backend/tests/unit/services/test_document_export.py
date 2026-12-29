from io import BytesIO

from openpyxl import load_workbook

from app.core.enums import DocumentKind
from app.models import Document
from app.schemas.document import CellValue, Sheet, SpreadsheetContent
from app.services.document_export import DocumentExporter


def spreadsheet(*sheets: Sheet) -> Document:
    content = SpreadsheetContent(sheets=list(sheets)).model_dump_json()
    return Document(title="Q1: Sales", kind=DocumentKind.SPREADSHEET, content=content)


def sheet(name: str, *rows: list[CellValue]) -> Sheet:
    return Sheet(name=name, columns=["Item", "Total"], rows=list(rows))


def test_markdown_keeps_its_text() -> None:
    file = DocumentExporter().export(Document(title="Brief", kind=DocumentKind.MARKDOWN, content="# Hi"))
    assert (file.filename, file.content) == ("brief.md", b"# Hi")


def test_spreadsheet_becomes_a_workbook() -> None:
    file = DocumentExporter().export(spreadsheet(sheet("Jan", ["Tea", 12.5], ["Mug"])))
    rows = list(load_workbook(BytesIO(file.content))["Jan"].values)
    assert file.filename == "q1-sales.xlsx"
    assert rows == [("Item", "Total"), ("Tea", 12.5), ("Mug", None)]


def test_text_that_looks_like_a_formula_stays_text() -> None:
    file = DocumentExporter().export(spreadsheet(sheet("Jan", ['=HYPERLINK("http://evil")', 1])))
    cell = load_workbook(BytesIO(file.content))["Jan"]["A2"]
    assert (cell.data_type, cell.value) == ("s", '=HYPERLINK("http://evil")')


def test_names_and_characters_excel_rejects_are_cleaned() -> None:
    file = DocumentExporter().export(
        spreadsheet(sheet("a/b", ["x\x00y", 1]), sheet("a/b"), sheet("[]"), sheet("n" * 50))
    )
    workbook = load_workbook(BytesIO(file.content))
    assert workbook.sheetnames == ["a b", "a b1", "Sheet", "n" * 31]
    assert workbook["a b"]["A2"].value == "xy"
