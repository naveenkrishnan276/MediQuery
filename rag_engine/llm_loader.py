import logging
import json
import os
import sys

import boto3
from botocore.exceptions import BotoCoreError, ClientError

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import (
    LLM_MODEL_NAME,       # same alias — now points to BEDROCK_MODEL_ID
    AWS_REGION,
    BEDROCK_MODEL_ID,
    MAX_NEW_TOKENS,
    TEMPERATURE,
    TOP_P,
)

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────
# Load .env manually (no python-dotenv required)
# ──────────────────────────────────────────────
env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
if os.path.exists(env_path):
    with open(env_path, encoding="utf-8-sig", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, val = line.split("=", 1)
                os.environ[key.strip()] = val.strip()


class BedrockClient:
    """
    Thin wrapper around boto3 bedrock-runtime.invoke_model().

    Targets: us.meta.llama3-3-70b-instruct-v1:0 (cross-region inference profile)
    Uses the native Llama 3 text-completion API (prompt / max_gen_len / temperature / top_p).
    Returns [{"generated_text": ...}] — same shape the rest of the pipeline expects.
    """

    def __init__(self, model_id: str = BEDROCK_MODEL_ID, region_name: str = AWS_REGION):
        self.model_id = model_id

        # boto3 picks up credentials from (in order):
        #   1. AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY env vars  (local dev)
        #   2. ~/.aws/credentials file
        #   3. IAM Task Role (when running on ECS/EC2 in production — no keys needed)
        self.bedrock_runtime = boto3.client(
            service_name="bedrock-runtime",
            region_name=region_name,
        )
        logger.info(
            f"BedrockClient initialised — model: {self.model_id}  region: {region_name}"
        )

    def __call__(
        self,
        prompt: str,
        max_new_tokens: int = MAX_NEW_TOKENS,
        temperature: float = TEMPERATURE,
        top_p: float = TOP_P,
        return_full_text: bool = False,   # kept for API compatibility, not used
    ):
        """
        Send the RAG prompt to Llama 3.3 70B on AWS Bedrock and return
        [{"generated_text": <answer>}] — identical shape to the old LM Studio client.

        Llama 3 native format wraps the prompt with the special tokens:
          <|begin_of_text|><|start_header_id|>user<|end_header_id|>
          {prompt}
          <|eot_id|><|start_header_id|>assistant<|end_header_id|>
        """
        # ── Llama 3 native prompt format ──────────────────────────────────
        llama_prompt = (
            "<|begin_of_text|>"
            "<|start_header_id|>user<|end_header_id|>\n\n"
            f"{prompt}"
            "<|eot_id|>"
            "<|start_header_id|>assistant<|end_header_id|>\n\n"
        )

        # ── Llama 3 native API payload ────────────────────────────────────
        payload = {
            "prompt":      llama_prompt,
            "max_gen_len": max_new_tokens,
            "temperature": temperature,
            "top_p":       top_p,
        }

        try:
            response = self.bedrock_runtime.invoke_model(
                modelId=self.model_id,
                contentType="application/json",
                accept="application/json",
                body=json.dumps(payload),
            )
        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            error_msg  = e.response["Error"]["Message"]
            raise RuntimeError(
                f"Bedrock ClientError [{error_code}]: {error_msg}"
            ) from e
        except BotoCoreError as e:
            raise RuntimeError(f"Bedrock BotoCoreError: {e}") from e

        # ── Parse Llama 3 response (key: "generation") ────────────────────
        try:
            response_body = json.loads(response["body"].read().decode("utf-8"))
            generated_text = response_body["generation"].strip()
        except (KeyError, json.JSONDecodeError) as e:
            raise RuntimeError(
                f"Unexpected Bedrock/Llama response format: {response_body!r}"
            ) from e

        return [{"generated_text": generated_text}]


class LLMLoader:
    """
    Singleton class — wraps BedrockClient so only one boto3 client
    is ever created, no matter how many times get_llm() is called.
    """

    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(LLMLoader, cls).__new__(cls)
            cls._instance.initialized = False
        return cls._instance

    def __init__(self, model_id: str = BEDROCK_MODEL_ID):
        if self.initialized:
            return

        self.model_id = model_id

        try:
            logger.info(f"Initialising AWS Bedrock client — model: '{self.model_id}'")
            self.pipeline = BedrockClient(model_id=self.model_id)
            self.initialized = True
            logger.info("AWS Bedrock client ready.")
        except Exception as e:
            logger.error(f"Failed to initialise Bedrock client: {e}")
            raise

    def get_pipeline(self):
        """Return the underlying BedrockClient callable."""
        return self.pipeline


def get_llm(model_id: str = LLM_MODEL_NAME) -> LLMLoader:
    """Reusable factory — returns the singleton LLMLoader."""
    return LLMLoader(model_id)
