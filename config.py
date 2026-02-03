# GitHub RAG Project
# Configuración centralizada

import os
from pathlib import Path
from dotenv import load_dotenv

# Cargar variables de entorno desde .env
load_dotenv()

# Paths
PROJECT_ROOT = Path(__file__).parent
DATA_DIR = PROJECT_ROOT / "data"
CHECKPOINTS_FILE = DATA_DIR / "checkpoints.json"

# OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
EMBEDDING_MODEL = "text-embedding-3-small"
LLM_MODEL = "gpt-4o-mini"

# ChromaDB
CHROMA_COLLECTION = "github_trending"
CHROMA_PERSIST_DIR = str(DATA_DIR / "chroma")

# Neptune (reutilizamos la configuración existente)
NEPTUNE_ENDPOINT = "db-neptune-2.cluster-c0pe6oao691z.us-east-1.neptune.amazonaws.com"
NEPTUNE_PORT = 8182
GREMLIN_URL = "wss://localhost:8182/gremlin"  # Via túnel SSH

# Scraping
GITHUB_TRENDING_URL = "https://github.com/trending"
REQUEST_TIMEOUT = 30000  # ms
MAX_RETRIES = 3
