import os 
from pathlib import Path
from autogen_ext.models.ollama import OllamaChatCompletionClient

MODEL = os.getenv("OLLAMA_MODEL" , "llama3.2")
HOST = os.getenv("OLLAMA_BASE_URL" , "http://localhost:11434")
ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE_DIR = ROOT / "output"
OUTPUT_DIT = ROOT / "output"
MAX_REVISIONS = 2


def create_model_client() -> OllamaChatCompletionClient:
    return OllamaChatCompletionClient(
        model=MODEL,
        host=HOST,
        model_info={
            "vision" : False,
            "function_calling" : True,
            "json_output" : True,
            "family" : "unknown",
            "structured_output" : True
        },
        options={
            "temperature" : 0.2,
            "num_ctx" : 8192
        }
    )