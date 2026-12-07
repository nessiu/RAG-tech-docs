import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")

DOCUMENTS_DIR = os.getenv("CORPUS_DIR", str(PROJECT_ROOT / "documents"))

CHROMA_PATH = os.getenv("CHROMA_PATH", str(PROJECT_ROOT / ".chroma"))

COLLECTION_NAME = os.getenv("COLLECTION_NAME", "docker_docs")

CORPUS_TOPIC = os.getenv(
    "CORPUS_TOPIC",
    "the provided documentation",
)

ASSISTANT_NAME = os.getenv("ASSISTANT_NAME", "Docs Assistant")