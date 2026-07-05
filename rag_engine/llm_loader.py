import logging
import json
import urllib.error
import urllib.request
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    LLM_MODEL_NAME,
    LM_STUDIO_BASE_URL,
    LM_STUDIO_TIMEOUT_SECONDS,
    MAX_NEW_TOKENS,
    TEMPERATURE,
    TOP_P,
)

logger = logging.getLogger(__name__)

# Try to load .env manually if python-dotenv isn't used globally
env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
if os.path.exists(env_path):
    with open(env_path, "r") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, val = line.split("=", 1)
                os.environ[key.strip()] = val.strip()

class LLMLoader:
    """
    Singleton class to load and manage the LLM client (LM Studio)
    to avoid multiple initializations.
    """
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(LLMLoader, cls).__new__(cls)
            cls._instance.initialized = False
        return cls._instance

    def __init__(self, model_id: str = LLM_MODEL_NAME):
        if self.initialized:
            return
            
        self.model_id = model_id

        try:
            logger.info("Initializing local LM Studio Client...")
            if not LM_STUDIO_BASE_URL:
                raise ValueError("LM_STUDIO_BASE_URL is empty. Set it to your local LM Studio server.")
            if not self.model_id:
                raise ValueError("LM_STUDIO_MODEL_NAME is empty. Set it to the exact model name loaded in LM Studio.")

            logger.info(f"Initializing LM Studio client at {LM_STUDIO_BASE_URL} using model '{self.model_id}'...")
            self.pipeline = LMStudioClient(
                base_url=LM_STUDIO_BASE_URL,
                model_id=self.model_id,
            )
            self.initialized = True
            logger.info("LM Studio client loaded successfully.")
                
        except Exception as e:
            logger.error(f"Failed to initialize LLM client: {e}")
            raise

    def get_pipeline(self):
        """Returns the loaded LLM client."""
        return self.pipeline

class LMStudioClient:
    """
    Minimal OpenAI-compatible client for LM Studio's local server.
    It mimics the transformers pipeline return shape used by the rest of the app.
    """
    def __init__(self, base_url: str, model_id: str):
        self.base_url = base_url.rstrip("/")
        self.model_id = model_id

    def __call__(self, prompt: str, max_new_tokens: int = MAX_NEW_TOKENS,
                 temperature: float = TEMPERATURE, top_p: float = TOP_P,
                 return_full_text: bool = False):
        del return_full_text

        payload = {
            "model": self.model_id,
            "messages": [
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            "temperature": temperature,
            "top_p": top_p,
            "max_tokens": max_new_tokens,
            "stream": False,
        }

        request = urllib.request.Request(
            url=f"{self.base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=LM_STUDIO_TIMEOUT_SECONDS) as response:
                response_data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            error_body = error.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"LM Studio request failed with HTTP {error.code}: {error_body}") from error
        except urllib.error.URLError as error:
            raise RuntimeError(f"Could not connect to LM Studio at {self.base_url}: {error.reason}") from error

        try:
            content = response_data["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError, AttributeError, TypeError) as error:
            raise RuntimeError(f"Unexpected LM Studio response format: {response_data}") from error

        return [{"generated_text": content}]

def get_llm(model_id: str = LLM_MODEL_NAME) -> LLMLoader:
    """Reusable function to get the single LLM instance."""
    return LLMLoader(model_id)
