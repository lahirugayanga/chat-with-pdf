import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

EMBED_MODEL = "text-embedding-3-small"
EMBED_DIM = 1536

_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def embed(texts):
    """Embed a list of strings -> list of vectors (same order)."""
    resp = _client.embeddings.create(model=EMBED_MODEL, input=texts)
    return [d.embedding for d in resp.data]