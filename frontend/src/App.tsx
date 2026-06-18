import { useState, useRef, useEffect, type ChangeEvent } from "react";
import { askQuery, ingestPdf, type Citation } from "./api";
import "./App.css";
import logoUrl from "./assets/Logo.png";

interface Message { role: "user" | "assistant"; content: string; citations?: Citation[]; }

const SUGGESTIONS = [
  "Summarize this document",
  "What are the key points?",
  "What does it cover?",
];

function Logo() {
  return (
    <span className="logo" aria-hidden>
      <img src={logoUrl} alt="" />
    </span>
  );
}

function UploadIcon() {
  return (
    <svg viewBox="0 0 24 24" width="16" height="16" fill="none">
      <path d="M12 16V4m0 0 4 4m-4-4-4 4" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M4 17v2a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-2" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
    </svg>
  );
}

function SendIcon() {
  return (
    <svg viewBox="0 0 24 24" width="18" height="18" fill="none">
      <path d="M22 2 15 22l-4-9-9-4 20-7Z" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
    </svg>
  );
}

export default function App() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [ingesting, setIngesting] = useState(false);
  const [status, setStatus] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement>(null);
  const busy = loading || ingesting;

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function send(text: string) {
    const q = text.trim();
    if (!q || busy) return;
    setMessages((m) => [...m, { role: "user", content: q }]);
    setInput("");
    setLoading(true);
    try {
      const res = await askQuery(q);
      setMessages((m) => [...m, { role: "assistant", content: res.answer, citations: res.citations }]);
    } catch (e) {
      setMessages((m) => [...m, { role: "assistant", content: `Error: ${(e as Error).message}` }]);
    } finally {
      setLoading(false);
    }
  }

  async function handleUpload(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = ""; // allow re-uploading the same file
    if (!file) return;
    setIngesting(true);
    setStatus(null);
    try {
      const res = await ingestPdf(file);
      setStatus(`Added ${res.ingested_chunks} chunks from ${res.source}`);
    } catch (err) {
      setStatus(`Upload failed: ${(err as Error).message}`);
    } finally {
      setIngesting(false);
    }
  }

  return (
    <div className="app">
      <header className="header">
        <div className="brand">
          <Logo />
          <h1>InsightPDF</h1>
        </div>
        <p className="tagline">
          Upload any PDF and start a conversation. Get answers grounded in your document's content, with source citations so you can verify every response.
        </p>
      </header>

      <div className="toolbar">
        <label className={`upload-btn ${ingesting ? "disabled" : ""}`}>
          <UploadIcon /> Add PDF
          <input type="file" accept="application/pdf" onChange={handleUpload} hidden disabled={ingesting} />
        </label>
        {ingesting && <span className="status analyzing"><span className="spinner" /> Analyzing PDF…</span>}
        {!ingesting && status && <span className="status">{status}</span>}
      </div>

      <main className="chat">
        {messages.length === 0 && (
          <div className="empty">
            <Logo />
            <h2>Ask anything about your PDF</h2>
            <p>Start with one of these, or type your own question.</p>
            <div className="suggestions">
              {SUGGESTIONS.map((s) => (
                <button key={s} className="chip" onClick={() => send(s)} disabled={busy}>{s}</button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m, i) => (
          <div key={i} className={`row ${m.role}`}>
            {m.role === "assistant" && <span className="avatar"><Logo /></span>}
            <div className="bubble-wrap">
              <div className="bubble">{m.content}</div>
              {m.citations?.length ? (
                <details className="sources">
                  <summary>{m.citations.length} sources</summary>
                  <div className="source-list">
                    {m.citations.map((c, j) => (
                      <span key={j} className="source-chip">{c.source} · p.{c.page}<em>{c.score}</em></span>
                    ))}
                  </div>
                </details>
              ) : null}
            </div>
          </div>
        ))}

        {loading && (
          <div className="row assistant">
            <span className="avatar"><Logo /></span>
            <div className="bubble typing"><span /><span /><span /></div>
          </div>
        )}
        <div ref={endRef} />
      </main>

      <div className="composer">
        <div className="composer-inner">
          <input
            value={input}
            placeholder={ingesting ? "Analyzing PDF…" : "Ask a question about your PDF"}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && send(input)}
            disabled={busy}
          />
          <button onClick={() => send(input)} disabled={busy || !input.trim()} aria-label="Send">
            <SendIcon />
          </button>
        </div>
      </div>
    </div>
  );
}