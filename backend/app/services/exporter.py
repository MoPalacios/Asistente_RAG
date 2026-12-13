# backend/app/services/exporter.py
import io
from typing import List
import openpyxl
from openpyxl.styles import Font, PatternFill
from ..models import Document

def generate_audit_excel(documents: List[Document]) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Reporte Auditoria IA"

    headers = [
        "ID Documento",
        "Archivo",
        "Tipo",
        "Categoría",
        "Entidad",
        "Monto",
        "Riesgo",
        "Resumen",
        "Fecha Carga",
    ]
    ws.append(headers)

    header_fill = PatternFill(start_color="1F2937", end_color="1F2937", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font

    for doc in documents:
        if not doc.records:
            ws.append([
                doc.id,
                doc.filename,
                doc.file_type,
                "Sin hallazgos",
                "-",
                0.0,
                "LOW",
                "No se extrajeron registros estructurados.",
                doc.created_at.strftime("%Y-%m-%d %H:%M") if doc.created_at else "",
            ])
        else:
            for rec in doc.records:
                ws.append([
                    doc.id,
                    doc.filename,
                    doc.file_type,
                    rec.category,
                    rec.entity_name,
                    rec.amount,
                    rec.risk_level,
                    rec.summary,
                    doc.created_at.strftime("%Y-%m-%d %H:%M") if doc.created_at else "",
                ])

    for column_cells in ws.columns:
        max_len = max(len(str(cell.value or "")) for cell in column_cells)
        col_letter = column_cells[0].column_letter
        ws.column_dimensions[col_letter].width = min(max_len + 4, 50)

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output.getvalue()