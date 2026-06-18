import os, shutil, tempfile
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import core

app = FastAPI(title="Vegetable RAG API")

# CORS so your Phase 5 React frontend can call this. Tighten origins before deploying.
origins = os.getenv("ALLOWED_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

class QueryRequest(BaseModel):
    query: str
    top_k: int = 20
    top_n: int = 5
    source: str | None = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ingest")
async def ingest(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are supported.")
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name
    try:
        n = core.ingest_pdf(tmp_path, source_name=file.filename)
    finally:
        os.remove(tmp_path)
    return {"ingested_chunks": n, "source": file.filename}


@app.post("/query")
def query(req: QueryRequest):
    if not req.query.strip():
        raise HTTPException(400, "Query must not be empty.")
    return core.answer(req.query, top_k=req.top_k, top_n=req.top_n, source=req.source)