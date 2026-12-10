import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    APP_NAME = "ResearchBridge AI"
    NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
    NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "researchbridge123")
    OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:8b")
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    OPENALEX_URL = "https://api.openalex.org"
    OPENALEX_MAILTO = os.getenv("OPENALEX_MAILTO", "")

settings = Settings()
