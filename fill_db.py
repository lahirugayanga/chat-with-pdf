import os
import core

DATA_PATH = "data"

total = 0
for fname in os.listdir(DATA_PATH):
    if fname.lower().endswith(".pdf"):
        n = core.ingest_pdf(os.path.join(DATA_PATH, fname))
        print(f"Ingested {n} chunks from {fname}")
        total += n
print(f"Done — {total} chunks in '{core.INDEX_NAME}' / namespace '{core.NAMESPACE}'.")