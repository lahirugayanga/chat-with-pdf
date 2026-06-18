import os, json, time
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from ragas import EvaluationDataset, evaluate, RunConfig
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper
from ragas.metrics import (
    LLMContextPrecisionWithReference,  # retrieval: are the retrieved chunks relevant?
    LLMContextRecall,                  # retrieval: did we retrieve everything needed?
    Faithfulness,                      # generation: is the answer grounded in context?
    ResponseRelevancy,                 # generation: does the answer address the question?
)

import core

load_dotenv()

JUDGE_MODEL = "gpt-4o-mini"   # any reliable cheap chat model; swap if it's deprecated


def run_pipeline(question):
    """Run the real RAG pipeline, returning (retrieved_context_texts, answer)."""
    contexts = core.rerank(question, core.retrieve(question))
    for attempt in range(3):                 # the free OpenRouter model can rate-limit on bursts
        try:
            answer = core.generate(question, contexts)
            break
        except Exception:
            if attempt == 2:
                raise
            time.sleep(5)
    return [c["text"] for c in contexts], answer


def main():
    with open("eval_set.json") as f:
        eval_set = json.load(f)

    print(f"Running the pipeline over {len(eval_set)} questions…")
    rows = []
    for item in eval_set:
        contexts, answer = run_pipeline(item["question"])
        rows.append({
            "user_input": item["question"],
            "retrieved_contexts": contexts,
            "response": answer,
            "reference": item["reference"],
        })
        print(f"  ✓ {item['question'][:60]}…")
    dataset = EvaluationDataset.from_list(rows)

    evaluator_llm = LangchainLLMWrapper(ChatOpenAI(model=JUDGE_MODEL, temperature=0))
    evaluator_emb = LangchainEmbeddingsWrapper(OpenAIEmbeddings(model="text-embedding-3-small"))

    print("Scoring with RAGAS (this calls the judge LLM)…")
    result = evaluate(
        dataset=dataset,
        metrics=[LLMContextPrecisionWithReference(), LLMContextRecall(),
                 Faithfulness(), ResponseRelevancy()],
        llm=evaluator_llm,
        embeddings=evaluator_emb,
        run_config=RunConfig(max_workers=4),   # keep modest for low-tier OpenAI rate limits
    )

    df = result.to_pandas()
    df.to_csv("eval_results.csv", index=False)               # per-question detail

    metric_cols = [c for c in df.columns if df[c].dtype.kind == "f"]
    table = ["| Metric | Score |", "|---|---|"]
    table += [f"| {c} | {df[c].mean():.3f} |" for c in metric_cols]
    table = "\n".join(table)

    with open("EVAL_RESULTS.md", "w") as f:
        f.write(f"# RAG Evaluation (RAGAS)\n\nEvaluated on {len(eval_set)} "
                f"questions over VH021.pdf.\n\n{table}\n")

    print("\n" + table)
    print("\nSaved per-question scores → eval_results.csv, summary table → EVAL_RESULTS.md")


if __name__ == "__main__":
    main()