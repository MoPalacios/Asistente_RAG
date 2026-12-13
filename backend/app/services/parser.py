from io import BytesIO
from fastapi import HTTPException
from openpyxl import load_workbook
from pypdf import PdfReader


def extract_text_from_file(filename: str, content: bytes) -> str:
    lower_name = filename.lower()

    if lower_name.endswith(".pdf"):
        reader = PdfReader(BytesIO(content))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages).strip()

    if lower_name.endswith(".xlsx"):
        wb = load_workbook(BytesIO(content), data_only=True)
        lines: list[str] = []
        for sheet in wb.worksheets:
            for row in sheet.iter_rows(values_only=True):
                non_empty = [str(cell) for cell in row if cell is not None]
                if non_empty:
                    lines.append(" | ".join(non_empty))
        return "\n".join(lines).strip()

    raise HTTPException(
        status_code=400,
        detail="Formato no soportado. Solo se permiten archivos .pdf o .xlsx",
    )