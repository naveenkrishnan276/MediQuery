import os

# Base Directory Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
JSON_DATA_PATH = os.path.join(DATA_DIR, "patient_records_clean.json")

# ChromaDB Configuration
CHROMA_DB_DIR = os.path.join(BASE_DIR, "vector_embedding", "chroma_db")
COLLECTION_NAME = "patient_records"

# LLM Configuration
# LM Studio exposes an OpenAI-compatible local server by default at:
# http://127.0.0.1:1234/v1
LM_STUDIO_BASE_URL = os.getenv("LM_STUDIO_BASE_URL", "https://b8fb-122-167-100-194.ngrok-free.app/v1")
LM_STUDIO_MODEL_NAME = os.getenv("LM_STUDIO_MODEL_NAME", "qwen/qwen3-4b")

# Backward-compatible alias used by the rest of the app.
LLM_MODEL_NAME = LM_STUDIO_MODEL_NAME

MAX_NEW_TOKENS = int(os.getenv("MAX_NEW_TOKENS", "1024"))
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.1"))
TOP_P = float(os.getenv("TOP_P", "0.9"))
LM_STUDIO_TIMEOUT_SECONDS = int(os.getenv("LM_STUDIO_TIMEOUT_SECONDS", "600"))

# Default Retrieval Settings
TOP_K_RETRIEVAL = 5
