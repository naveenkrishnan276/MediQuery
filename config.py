import os

# Base Directory Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
JSON_DATA_PATH = os.path.join(DATA_DIR, "patient_records_clean.json")

# ChromaDB Configuration
CHROMA_DB_DIR = os.path.join(BASE_DIR, "vector_embedding", "chroma_db")
COLLECTION_NAME = "patient_records"

# AWS Bedrock Configuration
# Supported model IDs: https://docs.aws.amazon.com/bedrock/latest/userguide/model-ids.html
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
BEDROCK_MODEL_ID = os.getenv("BEDROCK_MODEL_ID", "us.meta.llama3-3-70b-instruct-v1:0")

# Backward-compatible alias used by the rest of the app.
LLM_MODEL_NAME = BEDROCK_MODEL_ID

MAX_NEW_TOKENS = int(os.getenv("MAX_NEW_TOKENS", "1024"))
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.1"))
TOP_P = float(os.getenv("TOP_P", "0.9"))

# Default Retrieval Settings
TOP_K_RETRIEVAL = 5
