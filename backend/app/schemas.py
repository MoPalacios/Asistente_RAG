# backend/app/schemas.py
from datetime import datetime
from typing import List, Literal
from pydantic import BaseModel, Field

class ExtractedItem(BaseModel):
    category: str = Field(
        ...,
        description="Categoría del hallazgo o registro, ej: 'Contrato', 'Factura', 'Riesgo Legal', 'Activo'"
    )
    entity_name: str = Field(
        ...,
        description="Nombre de la entidad, persona, empresa, propiedad, vehículo o ítem involucrado"
    )
    amount: float = Field(
        default=0.0,
        description="Monto numérico asociado si existe (en moneda base o CLP/USD), si no hay monto usar 0.0"
    )
    risk_level: Literal["LOW", "MEDIUM", "HIGH"] = Field(
        default="LOW",
        description="Nivel de riesgo o prioridad detectado en el registro"
    )
    summary: str = Field(
        ...,
        description="Resumen breve y claro (1-2 oraciones) del hallazgo o cláusula"
    )

class DocumentAnalysisResult(BaseModel):
    records: List[ExtractedItem] = Field(
        default_factory=list,
        description="Lista de elementos estructurados extraídos desde el documento"
    )

class ExtractedRecordResponse(BaseModel):
    id: int
    category: str
    entity_name: str
    amount: float
    risk_level: str
    summary: str

    class Config:
        from_attributes = True

class DocumentResponse(BaseModel):
    id: int
    filename: str
    file_type: str
    status: str
    created_at: datetime
    records: List[ExtractedRecordResponse] = []

    class Config:
        from_attributes = True

class CategoryStat(BaseModel):
    category: str
    total_records: int
    total_amount: float
    high_risk_count: int