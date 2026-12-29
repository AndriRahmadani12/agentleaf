import re
from dataclasses import dataclass
from io import BytesIO

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from app.core.enums import DocumentKind
from app.models.document import Document
from app.schemas.document import CellValue, Sheet, SpreadsheetContent

NON_FILENAME = re.compile(r"[^A-Za-z0-9]+")
XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
# limits set by Excel itself
INVALID_SHEET_NAME = re.compile(r"[\[\]:*?/\\]")
MAX_SHEET_NAME_CHARS = 31
MAX_CELL_CHARS = 32767
MAX_COLUMN_WIDTH = 60


@dataclass(frozen=True)
class ExportedFile:
    filename: str
    media_type: str
    content: bytes


class DocumentExporter:
    def export(self, document: Document) -> ExportedFile:
        stem = NON_FILENAME.sub("-", document.title).strip("-").lower() or "document"
        if document.kind == DocumentKind.SPREADSHEET:
            content = SpreadsheetContent.model_validate_json(document.content)
            return ExportedFile(f"{stem}.xlsx", XLSX_MEDIA_TYPE, self._workbook(content))
        return ExportedFile(f"{stem}.md", "text/markdown; charset=utf-8", document.content.encode())

    def _workbook(self, content: SpreadsheetContent) -> bytes:
        workbook = Workbook()
        workbook.remove(workbook.worksheets[0])
        for sheet in content.sheets:
            # openpyxl adds a number when two sheets share a name
            name = INVALID_SHEET_NAME.sub(" ", sheet.name).strip(" '")[:MAX_SHEET_NAME_CHARS]
            self._fill(workbook.create_sheet(name or "Sheet"), sheet)
        buffer = BytesIO()
        workbook.save(buffer)
        return buffer.getvalue()

    def _fill(self, worksheet: Worksheet, sheet: Sheet) -> None:
        table: list[list[CellValue]] = [[*sheet.columns], *sheet.rows]
        for row_number, row in enumerate(table, 1):
            for column_number, value in enumerate(row, 1):
                self._write(worksheet, row_number, column_number, value)
        for cell in worksheet[1]:
            cell.font = Font(bold=True)
        worksheet.freeze_panes = "A2"
        for index in range(1, worksheet.max_column + 1):
            longest = max((len(str(row[index - 1])) for row in table if len(row) >= index), default=0)
            worksheet.column_dimensions[get_column_letter(index)].width = min(longest + 2, MAX_COLUMN_WIDTH)

    @staticmethod
    def _write(worksheet: Worksheet, row: int, column: int, value: CellValue) -> None:
        cell = worksheet.cell(row, column)
        if not isinstance(value, str):
            cell.value = value
            return
        cell.value = ILLEGAL_CHARACTERS_RE.sub("", value)[:MAX_CELL_CHARS]
        # cells can hold text copied from the web, so "=..." must never run as a formula
        cell.data_type = "s"
