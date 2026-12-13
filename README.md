docuflow-ai/
├── backend/                  # FastAPI (Python 3.11+)
│   ├── app/
│   │   ├── main.py           # Entrypoint y configuración CORS
│   │   ├── database.py       # Conexión a PostgreSQL (SQLAlchemy)
│   │   ├── models.py         # Tablas SQL (Documentos, Extracciones, Auditorías)
│   │   ├── schemas.py        # Validación Pydantic + Estructura para el LLM
│   │   ├── services/
│   │   │   ├── parser.py     # Lectura de PDF (pypdf) y Excel (openpyxl)
│   │   │   ├── ai_engine.py  # Extracción estructurada con LLM (OpenAI/Anthropic)
│   │   │   └── exporter.py   # Generación de reporte Excel (.xlsx)
│   │   └── routers/
│   │       └── documents.py  # Endpoints REST (/upload, /documents, /stats, /export)
│   ├── requirements.txt
│   └── .env.example
├── frontend/                 # Next.js 14+ (App Router, TypeScript, Tailwind CSS)
│   ├── src/
│   │   ├── app/
│   │   │   └── page.tsx      # Dashboard principal + Subida de archivos + Tabla
│   │   ├── components/
│   │   │   ├── UploadZone.tsx
│   │   │   ├── StatsCards.tsx
│   │   │   └── DocumentTable.tsx
│   │   └── lib/
│   │       └── api.ts        # Cliente tipado hacia FastAPI
└── README.md                 # Documentación profesional para reclutadores