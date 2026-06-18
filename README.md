<div align="center">

# <img src="Demo/Logo.png" width="40" alt="Logo" style="vertical-align: middle; margin-right: 10px;"> InsightPDF

**Chat with any PDF — answers generated only from your document, with cited sources you can verify.**

[![Live Demo](https://img.shields.io/badge/Live_Demo-insight--pdf-6366f1?style=for-the-badge)](https://insight-pdf-nu.vercel.app)
&nbsp;
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge)](LICENSE)

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)
![Pinecone](https://img.shields.io/badge/Pinecone-Serverless-000000)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)
![RAGAS](https://img.shields.io/badge/Evaluated_with-RAGAS-orange)

</div>

<div align="center">
  <img src="Demo/RAGDemo.gif" alt="RAG Demo">
</div>

---

## Overview

**InsightPDF** is a production-style Retrieval-Augmented Generation (RAG) application. Upload any PDF and ask questions about it — every answer is generated **only** from the document's content and ships with **source citations** (filename + page) so you can trace each response back to where it came from.

The project is built as a real system rather than a notebook demo: a shared retrieval core, a containerized FastAPI service, a React/TypeScript frontend, and — unusually for a RAG project — a **RAGAS evaluation harness** that measures retrieval and generation quality with numbers.

> **🔗 Live demo:** [insight-pdf-nu.vercel.app](https://insight-pdf-nu.vercel.app)
> The API runs on a free tier and may take ~1 minute to cold-start on the first request after inactivity.

---

## Features

- **Grounded answers with citations** — responses are constrained to retrieved context; each answer returns the source chunks (file + page + relevance score).
- **Two-stage retrieval** — dense vector search over-fetches candidates, then a cross-encoder **reranker** re-scores them so the most relevant chunks reach the model.
- **Multi-document support** — ingest multiple PDFs; optional metadata filtering restricts a query to a specific source.
- **Real-time PDF upload** — add documents through the UI or the API; chunks are embedded and upserted on the fly.
- **Service architecture** — a single `core.py` library is exposed through a FastAPI service and reused by CLI tools and the evaluation harness.
- **Measured quality** — a RAGAS harness scores faithfulness, answer relevancy, and retrieval precision/recall on a curated test set.
- **Fully deployed** — containerized API on Render, static frontend on Vercel.

---

## Architecture

RAG is two pipelines sharing one vector store: an **offline ingestion** path that writes, and an **online query** path that reads.

```mermaid
flowchart TB
    subgraph ingest["📥 Ingestion pipeline (offline)"]
        direction LR
        A[PDF upload] --> B[Chunk<br/>size 300 / overlap 100]
        B --> C[Embed<br/>OpenAI text-embedding-3-small]
    end

    DB[("🗄️ Pinecone serverless<br/>vectors · metadata · namespaces")]

    subgraph query["💬 Query pipeline (online)"]
        direction LR
        Q[User question] --> E[Embed query]
        R[Rerank<br/>bge-reranker-v2-m3<br/>top-20 → top-5] --> G[Generate<br/>OpenRouter LLM]
        G --> ANS[Answer + citations]
    end

    C -- upsert --> DB
    E -- top-k search --> DB
    DB -- candidates --> R

    subgraph stack["🖥️ Delivery"]
        FE[React + Vite + TypeScript<br/>Vercel] -->|HTTPS| API[FastAPI service<br/>Docker · Render]
    end
    API -. calls .-> query
    API -. calls .-> ingest
```

**Flow in words:** A PDF is split into overlapping chunks, embedded with OpenAI, and upserted into Pinecone with `{source, page, text}` metadata. At query time, the question is embedded, Pinecone returns the top-20 nearest chunks, a cross-encoder reranks them down to the 5 most relevant, and those are passed as grounding context to the LLM, which returns an answer plus the citation list.

---

## Tech stack

| Layer | Technology | Why |
|---|---|---|
| **Frontend** | React 19, Vite, TypeScript | Fast, typed SPA chat UI |
| **API** | FastAPI, Uvicorn | Async service with auto-generated OpenAPI docs |
| **Vector DB** | Pinecone (serverless) | Managed vector store with metadata filtering + hosted reranking |
| **Embeddings** | OpenAI `text-embedding-3-small` (1536-d) | High-quality dense embeddings |
| **Reranker** | Pinecone `bge-reranker-v2-m3` | Cross-encoder second-stage ranking |
| **LLM** | OpenRouter | Pluggable generation endpoint |
| **Chunking** | LangChain `RecursiveCharacterTextSplitter` | Recursive, overlap-aware splitting |
| **Evaluation** | RAGAS | Faithfulness / relevancy / context metrics |
| **Container** | Docker | Reproducible, portable API image |
| **Hosting** | Render (API) · Vercel (frontend) | Free-tier, Git-push deployment |

---

## Project structure

```
chat-with-pdf/
├── core.py                # Shared RAG library: ensure_index, ingest_pdf, retrieve, rerank, generate, answer
├── app.py                 # FastAPI service: /health, /ingest, /query
├── embed.py               # Embedding helper (single source of truth for the model + dimension)
├── fill_db.py             # CLI: batch-ingest every PDF in data/
├── ask.py                 # CLI: ask a question from the terminal
├── streamlit_app.py       # Streamlit UI (alternative to the React frontend)
├── evaluate_rag.py        # RAGAS evaluation harness
├── eval_set.json          # Curated question/reference test set
├── EVAL_RESULTS.md        # Generated evaluation summary
├── Dockerfile             # API container definition
├── requirements.txt       # Full dependencies (app + CLIs)
├── requirements_docker.txt# Lean dependencies for the deployed API image
├── data/                  # Source PDFs (sample: VH021.pdf)
└── frontend/              # React + Vite + TypeScript app
    ├── src/
    │   ├── App.tsx        # Chat UI
    │   ├── api.ts         # Typed API client
    │   ├── App.css
    │   └── index.css
    └── public/            # Static assets (logo, etc.)
```

---

## Getting started (local)

### Prerequisites

- Python 3.12+
- Node 18+ and `pnpm` (or `npm`)
- API keys: **Pinecone**, **OpenAI** (embeddings), **OpenRouter** (generation)

### 1. Clone and configure

```bash
git clone https://github.com/lahirugayanga/chat-with-pdf.git
cd chat-with-pdf
```

Create a `.env` file in the project root:

```env
PINECONE_API_KEY=your_pinecone_key
OPENAI_API_KEY=your_openai_key
OPENROUTER_API_KEY=your_openrouter_key
# Optional: restrict CORS in production (comma-separated origins)
ALLOWED_ORIGINS=*
```

### 2. Backend

```bash
python -m venv rag && source rag/bin/activate
pip install -r requirements.txt

# Ingest the sample PDF (creates the Pinecone index and fills it)
python fill_db.py

# Start the API
uvicorn app:app --reload
```

The API is now at `http://127.0.0.1:8000`, with interactive docs at **`/docs`**.

### 3. Frontend

```bash
cd frontend
pnpm install

# Point the UI at your API
echo "VITE_API_URL=http://127.0.0.1:8000" > .env.local

pnpm dev
```

Open `http://localhost:5173`, upload a PDF, and start asking questions.

> **Quick CLI test** (no UI): `python ask.py` lets you query from the terminal.

---

## Running with Docker

The API ships as a container, using the lean `requirements_docker.txt`:

```bash
docker build -t insightpdf-api .
docker run -p 8000:8000 --env-file .env insightpdf-api
```

The container binds to `$PORT` (defaulting to 8000), so the same image runs unchanged on Render, Cloud Run, or Fly.io.

---

## API reference

| Method | Endpoint | Body | Returns |
|---|---|---|---|
| `GET` | `/health` | — | `{"status": "ok"}` |
| `POST` | `/ingest` | `multipart/form-data` with a `file` (PDF) | `{"ingested_chunks": N, "source": "..."}` |
| `POST` | `/query` | `{"query": str, "top_k"?: int, "top_n"?: int, "source"?: str}` | `{"answer": str, "citations": [...]}` |

**Example query:**

```bash
curl -X POST https://<your-api>/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What are the benefits of composting?", "top_n": 5}'
```

```json
{
  "answer": "Composting yields a high-quality soil amendment that greatly benefits Florida's infertile native soils...",
  "citations": [
    { "source": "VH021.pdf", "page": 1, "score": 0.878 },
    { "source": "VH021.pdf", "page": 0, "score": 0.056 }
  ]
}
```

> `source` is an optional metadata filter; omit it (or send `null`) to search across all documents.

---

## Evaluation

Most RAG demos stop at "it works." This one is **measured**. The harness (`evaluate_rag.py`) runs the real pipeline over a curated test set (`eval_set.json`) and scores it with [RAGAS](https://docs.ragas.io/), using an LLM judge.

```bash
# Run in an isolated environment to avoid dependency conflicts with the serving stack
python -m venv rag-eval && source rag-eval/bin/activate
pip install "ragas==0.2.15" langchain-openai langchain-community pinecone openai langchain-text-splitters python-dotenv
python evaluate_rag.py
```

### Results (20-question test set over `VH021.pdf`)

| Metric | Score | Measures |
|---|---|---|
| **Context precision** | **0.960** | Are the retrieved chunks relevant? |
| **Context recall** | **1.000** | Did retrieval surface everything needed? |
| **Faithfulness** | **0.785** | Is the answer grounded in the retrieved context? |
| **Answer relevancy** | **0.650** | Does the answer directly address the question? |

**Reading the numbers:** retrieval is excellent (0.96–1.0), which validates the two-stage vector + rerank design. The lower generation scores trace to the lightweight free LLM occasionally adding or padding content — a clear, measurable target for improvement rather than a guess.

---

## Deployment

| Component | Platform | Notes |
|---|---|---|
| **API** | Render (Docker web service) | Set `PINECONE_API_KEY`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `ALLOWED_ORIGINS` as env vars. Free tier cold-starts after idle. |
| **Frontend** | Vercel | Root directory `frontend`; set `VITE_API_URL` to the API URL. |
| **Vector DB** | Pinecone (serverless) | Managed — no migration needed; the deployed API points at the same index. |

Both deploy on every push to `main` from this repo (one repo, two targets).

---

## Configuration reference

| Variable | Used by | Purpose |
|---|---|---|
| `PINECONE_API_KEY` | API / CLIs | Pinecone access |
| `OPENAI_API_KEY` | API / CLIs / eval | Embeddings + RAGAS judge |
| `OPENROUTER_API_KEY` | API / CLIs | LLM generation |
| `ALLOWED_ORIGINS` | API | CORS allow-list (defaults to `*`) |
| `VITE_API_URL` | Frontend | Base URL of the deployed API |
| `VITE_BASE_PATH` | Frontend | Base path for asset resolution (`/` for Vercel) |

---

## Roadmap

Concrete next steps, each tied to a measured weakness:

- [ ] **Faithfulness (0.785 → ↑):** tighten the system prompt and add a rerank-score threshold so weak chunks never reach the LLM.
- [ ] **Answer relevancy (0.650 → ↑):** swap the free model for a stronger LLM and re-run the harness to quantify the gain.
- [ ] Conversation memory / multi-turn query rewriting.
- [ ] Per-document namespaces for true multi-tenancy.
- [ ] Streaming responses in the UI.

---

## License

Released under the [MIT License](LICENSE).

## Acknowledgments

Sample document: *Florida Vegetable Gardening Guide* (UF/IFAS Extension, SP 103). Built with FastAPI, React, Pinecone, OpenAI, OpenRouter, and RAGAS.
