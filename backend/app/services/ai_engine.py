# backend/app/services/ai_engine.py
from openai import OpenAI
from ..config import settings
from ..schemas import DocumentAnalysisResult

def analyze_document_text(text: str, filename: str) -> DocumentAnalysisResult:
    if not settings.openai_api_key:
        raise RuntimeError("Falta configurar OPENAI_API_KEY en las variables de entorno.")

    client = OpenAI(api_key=settings.openai_api_key)

    clipped_text = text[: settings.max_text_chars_for_ai]

    prompt = (
        f"Analiza el siguiente contenido extraído del archivo '{filename}'. "
        "Identifica los registros, cláusulas, transacciones, activos o puntos relevantes "
        "y clasifícalos de forma estructurada. Si el texto es breve o tiene pocos datos, "
        "extrae al menos un resumen estructurado útil."
    )

    response = client.responses.parse(
        model=settings.openai_model,
        input=[
            {
                "role": "system",
                "content": (
                    "Eres un analista de datos y auditoría documental preciso y conciso. "
                    "Extrae información estructurada fiel al texto entregado sin inventar cifras."
                ),
            },
            {
                "role": "user",
                "content": f"{prompt}\n\nCONTENIDO DEL DOCUMENTO:\n{clipped_text}",
            },
        ],
        text_format=DocumentAnalysisResult,
    )

    if response.output_parsed is None:
        return DocumentAnalysisResult(records=[])

    return response.output_parsed