import requests
import streamlit as st

API_URL = "http://127.0.0.1:8001"   # <-- match your `uvicorn --port`

st.set_page_config(page_title="Grow-Veg RAG", page_icon="🌱")
st.title("🌱 Grow-Veg RAG")
st.caption("Ask about growing vegetables in Florida — answers grounded in your PDFs.")


def render_sources(citations):
    if citations:
        with st.expander("Sources"):
            for c in citations:
                st.markdown(f"- **{c['source']}** · p.{c['page']} · score {c['score']}")


# --- Sidebar: ingestion + retrieval controls ---
with st.sidebar:
    st.header("Documents")
    uploaded = st.file_uploader("Add a PDF to the knowledge base", type="pdf")
    if uploaded and st.button("Ingest"):
        with st.spinner(f"Ingesting {uploaded.name}…"):
            resp = requests.post(
                f"{API_URL}/ingest",
                files={"file": (uploaded.name, uploaded.getvalue(), "application/pdf")},
            )
        if resp.ok:
            data = resp.json()
            st.success(f"Added {data['ingested_chunks']} chunks from {data['source']}")
        else:
            st.error(f"Ingest failed: {resp.text}")

    st.header("Retrieval")
    top_n = st.slider("Chunks to use (top_n)", 1, 10, 5)
    source = st.text_input("Filter by source filename (optional)") or None

# --- Chat history lives in session state ---
if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        render_sources(msg.get("citations"))

# --- Handle a new question ---
if prompt := st.chat_input("What do you want to know?"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking…"):
            resp = requests.post(
                f"{API_URL}/query",
                json={"query": prompt, "top_n": top_n, "source": source},
            )
        if resp.ok:
            data = resp.json()
            answer, citations = data["answer"], data["citations"]
        else:
            answer, citations = f"Error: {resp.text}", []
        st.markdown(answer)
        render_sources(citations)

    st.session_state.messages.append(
        {"role": "assistant", "content": answer, "citations": citations}
    )