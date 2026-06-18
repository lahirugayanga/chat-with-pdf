const API_URL = import.meta.env.VITE_API_URL as string;

export interface Citation { source: string; page: number; score: number; }
export interface QueryResponse { answer: string; citations: Citation[]; }

export async function askQuery(query: string, topN = 5, source?: string): Promise<QueryResponse> {
  const res = await fetch(`${API_URL}/query`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, top_n: topN, source: source ?? null }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function ingestPdf(file: File): Promise<{ ingested_chunks: number; source: string }> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${API_URL}/ingest`, { method: "POST", body: form });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}