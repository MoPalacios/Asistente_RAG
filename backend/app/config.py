# backend/app/config.py
import os
from pydantic import BaseModel

class Settings(BaseModel):
    database_url: str = os.getenv("DATABASE_URL")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    max_file_size_mb: int = int(os.getenv("MAX_FILE_SIZE_MB", "2"))
    max_daily_ai_uploads: int = int(os.getenv("MAX_DAILY_AI_UPLOADS", "5"))
    max_text_chars_for_ai: int = int(os.getenv("MAX_TEXT_CHARS_FOR_AI", "10000"))

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

settings = Settings()