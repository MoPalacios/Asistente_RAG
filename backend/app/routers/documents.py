# backend/app/routers/documents.py
from datetime import datetime, timezone
import io
from typing import List
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import case, func
from sqlalchemy.orm import Session, joinedload

from ..config import settings
from ..database import get_db
from ..models import Document, ExtractedRecord
from ..schemas import CategoryStat, DocumentResponse
from ..services.ai_engine import analyze_document_text
from ..services.exporter import generate_audit_excel
from ..services.parser import extract_text_from_file

router = APIRouter(prefix="/api", tags=["Documents"])

class UsageLimitsResponse(BaseModel):
    max_file_size_mb: int
    max_daily_ai_uploads: int
    used_today: int
    remaining_today: int

def _start_of_today_utc() -> datetime:
    now = datetime.now(timezone.utc)
    return now.replace(hour=0, minute=0, second=0, microsecond=0).replace(tzinfo=None)

def _count_today_uploads(db: Session) -> int:
    start_today = _start_of_today_utc()
    count = (
        db.query(func.count(Document.id))
        .filter(Document.created_at >= start_today)
        .scalar()
    )
    return int(count or 0)

@router.get("/limits", response_model=UsageLimitsResponse)
def get_usage_limits(db: Session = Depends(get_db)):
    used_today = _count_today_uploads(db)
    remaining_today = max(settings.max_daily_ai_uploads - used_today, 0)
    return UsageLimitsResponse(
        max_file_size_mb=settings.max_file_size_mb,
        max_daily_ai_uploads=settings.max_daily_ai_uploads,
        used_today=used_today,
        remaining_today=remaining_today,
    )

@router.post("/documents/upload", response_model=DocumentResponse)
async def upload_and_analyze_document(
    file: UploadFile = File(...), 
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Nombre de archivo inválido.")

    lower_name = file.filename.lower()
    if lower_name.endswith(".pdf"):
        file_type = "pdf"
    elif lower_name.endswith(".xlsx"):
        file_type = "xlsx"
    else:
        raise HTTPException(status_code=400, detail="Solo se admiten archivos .pdf y .xlsx.")

    # 1. Revisar cupo diario antes de gastar tokens
    used_today = _count_today_uploads(db)
    if used_today >= settings.max_daily_ai_uploads:
        raise HTTPException(
            status_code=429,
            detail=(
                f"Se alcanzó el límite diario de {settings.max_daily_ai_uploads} análisis con IA "
                "para este entorno de demostración."
            ),
        )

    # 2. Leer con tope de tamaño en memoria para evitar archivos gigantes
    max_bytes = settings.max_file_size_bytes
    reported_size = getattr(file, "size", None)
    if reported_size is not None and reported_size > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=(
                f"El archivo pesa {reported_size / (1024 * 1024):.2f} MB "
                f"y supera el límite permitido de {settings.max_file_size_mb} MB."
            ),
        )

    chunks = []
    total_read = 0
    chunk_size = 64 * 1024

    while True:
        chunk = await file.read(chunk_size)
        if not chunk:
            break
        total_read += len(chunk)
        if total_read > max_bytes:
            raise HTTPException(
                status_code=413,
                detail=(
                    f"El archivo pesa {total_read / (1024 * 1024):.2f} MB "
                    f"y supera el límite permitido de {settings.max_file_size_mb} MB."
                ),
            )
        chunks.append(chunk)

    file_bytes = b"".join(chunks)
    if not file_bytes:
        raise HTTPException(status_code=400, detail="El archivo está vacío.")

    # 3. Extraer texto de PDF o Excel
    try:
        extracted_text = extract_text_from_file(file.filename, file_bytes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="No se pudo leer el archivo. Verifica que no esté corrupto ni protegido con contraseña.",
        )

    if not extracted_text.strip():
        raise HTTPException(
            status_code=422,
            detail="No se pudo extraer texto legible del archivo (podría ser un PDF escaneado sin OCR).",
        )

    # 4. Analizar con IA y guardar en PostgreSQL
    doc = Document(
        filename=file.filename,
        file_type=file_type,
        status="processed",
    )
    db.add(doc)
    db.flush()

    try:
        analysis = analyze_document_text(extracted_text, file.filename)
        for item in analysis.records:
            record = ExtractedRecord(
                document_id=doc.id,
                category=item.category,
                entity_name=item.entity_name,
                amount=item.amount,
                risk_level=item.risk_level,
                summary=item.summary,
            )
            db.add(record)

        db.commit()
        db.refresh(doc)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error procesando con IA: {str(e)}")

    return doc

@router.get("/documents", response_model=List[DocumentResponse])
def list_documents(db: Session = Depends(get_db)):
    docs = (
        db.query(Document)
        .options(joinedload(Document.records))
        .order_by(Document.created_at.desc())
        .all()
    )
    return docs

@router.get("/stats", response_model=List[CategoryStat])
def get_category_stats(db: Session = Depends(get_db)):
    rows = (
        db.query(
            ExtractedRecord.category.label("category"),
            func.count(ExtractedRecord.id).label("total_records"),
            func.coalesce(func.sum(ExtractedRecord.amount), 0.0).label("total_amount"),
            func.coalesce(
                func.sum(case((ExtractedRecord.risk_level == "HIGH", 1), else_=0)),
                0,
            ).label("high_risk_count"),
        )
        .join(Document, ExtractedRecord.document_id == Document.id)
        .group_by(ExtractedRecord.category)
        .order_by(func.sum(ExtractedRecord.amount).desc())
        .all()
    )

    return [
        CategoryStat(
            category=row.category,
            total_records=row.total_records,
            total_amount=float(row.total_amount),
            high_risk_count=int(row.high_risk_count),
        )
        for row in rows
    ]

@router.get("/export/excel")
def export_excel(db: Session = Depends(get_db)):
    docs = (
        db.query(Document)
        .options(joinedload(Document.records))
        .order_by(Document.created_at.desc())
        .all()
    )
    excel_bytes = generate_audit_excel(docs)
    return StreamingResponse(
        io.BytesIO(excel_bytes),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=docuflow_auditoria.xlsx"},
    )