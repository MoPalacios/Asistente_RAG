# documents: Guarda la metadata del archivo subido (id, filename, file_type, status, created_at).
# extracted_records: Guarda los ítems o cláusulas extraídas por la IA vinculadas a ese documento (id, document_id [FK], category, entity_name, amount, risk_level, summary).

from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from .database import Base

class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    file_type = Column(String(20), nullable=False)  # 'pdf' o 'xlsx'
    status = Column(String(50), default="processed")
    created_at = Column(DateTime, default=datetime.utcnow)

    records = relationship("ExtractedRecord", back_populates="document", cascade="all, delete-orphan")


class ExtractedRecord(Base):
    __tablename__ = "extracted_records"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    category = Column(String(100), nullable=False)     # Ej: 'Contrato', 'Factura', 'Riesgo Legal'
    entity_name = Column(String(255), nullable=False)  # Ej: Proveedor, Cliente o Propiedad
    amount = Column(Float, default=0.0)
    risk_level = Column(String(20), default="LOW")     # 'LOW', 'MEDIUM', 'HIGH'
    summary = Column(Text, nullable=False)

    document = relationship("Document", back_populates="records")