import os
from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec
from openai import OpenAI
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from embed import embed, EMBED_DIM

load_dotenv()

INDEX_NAME = "growing-vegetables"
NAMESPACE = "vh021"
RERANK_MODEL = "bge-reranker-v2-m3"

pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
_llm = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=os.getenv("OPENROUTER_API_KEY"))


def ensure_index():
    """Create the index, rebuilding if the embedding dimension changed."""
    if pc.has_index(INDEX_NAME) and pc.describe_index(INDEX_NAME).dimension != EMBED_DIM:
        pc.delete_index(INDEX_NAME)
    if not pc.has_index(INDEX_NAME):
        pc.create_index(
            name=INDEX_NAME, dimension=EMBED_DIM, metric="cosine",
            spec=ServerlessSpec(cloud="aws", region="us-east-1"),
        )
    return pc.Index(INDEX_NAME)


def ingest_pdf(file_path, source_name=None):
    """Chunk, embed, and upsert one PDF. Returns the number of chunks stored."""
    index = ensure_index()
    source = source_name or os.path.basename(file_path)

    raw = PyPDFLoader(file_path).load()
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=300, chunk_overlap=100, length_function=len, is_separator_regex=False,
    )
    chunks = splitter.split_documents(raw)
    texts = [c.page_content for c in chunks]

    vectors, BATCH = [], 100
    for start in range(0, len(texts), BATCH):
        for j, emb in enumerate(embed(texts[start:start + BATCH])):
            i = start + j
            vectors.append({
                "id": f"{source}-{i}",          # source-scoped ids: multiple PDFs won't collide
                "values": emb,
                "metadata": {
                    "source": source,
                    "page": chunks[i].metadata.get("page", -1),
                    "text": texts[i],
                },
            })
    index.upsert(vectors=vectors, namespace=NAMESPACE, batch_size=100)
    return len(vectors)


def retrieve(query, top_k=20, source=None):
    """Stage 1: vector search (over-fetch), with optional source filter."""
    index = pc.Index(INDEX_NAME)
    flt = {"source": {"$eq": source}} if source else None
    res = index.query(
        vector=embed([query])[0], top_k=top_k,
        include_metadata=True, namespace=NAMESPACE, filter=flt,
    )
    return res.matches


def rerank(query, matches, top_n=5):
    """Stage 2: cross-encoder re-scores the candidates, keep the best top_n."""
    if not matches:
        return []
    docs = [m.metadata["text"] for m in matches]
    ranked = pc.inference.rerank(
        model=RERANK_MODEL, query=query, documents=docs,
        top_n=min(top_n, len(docs)), return_documents=False,
    )
    out = []
    for r in ranked.data:
        idx = r["index"] if isinstance(r, dict) else r.index
        score = r["score"] if isinstance(r, dict) else r.score
        m = matches[idx]                       # map rank back to the original match
        out.append({
            "text": m.metadata["text"],
            "score": score,
            "source": m.metadata.get("source"),
            "page": m.metadata.get("page"),
        })
    return out


SYSTEM_TEMPLATE = """
You are a helpful assistant. You answer questions about growing vegetables in Florida.
You only answer based on the data provided below. You don't use your internal knowledge
and you don't make things up. If the answer isn't in the data, say: I don't know
--------------------
The data:
{context}
"""


def generate(query, contexts):
    context_text = "\n\n".join(c["text"] for c in contexts)
    resp = _llm.chat.completions.create(
        model="openrouter/free",
        messages=[
            {"role": "system", "content": SYSTEM_TEMPLATE.format(context=context_text)},
            {"role": "user", "content": query},
        ],
    )
    return resp.choices[0].message.content


def answer(query, top_k=20, top_n=5, source=None):
    """Full pipeline: retrieve -> rerank -> generate. Returns answer + citations."""
    contexts = rerank(query, retrieve(query, top_k=top_k, source=source), top_n=top_n)
    if not contexts:
        return {"answer": "I don't know", "citations": []}
    return {
        "answer": generate(query, contexts),
        "citations": [
            {"source": c["source"], "page": c["page"], "score": round(c["score"], 3)}
            for c in contexts
        ],
    }