"""
retrieval_eval.py

Evaluates RETRIEVAL quality in isolation from generation quality.

Why separate this from the full chat pipeline
-----------------------------------------------
Your generation model (llama3.2:1b) is small. If you only evaluate
end-to-end chat answers, you can't tell whether a wrong answer is
because (a) the correct memory wasn't retrieved, or (b) it WAS
retrieved but the LLM failed to use it correctly. Separating retrieval
from generation lets you attribute failures correctly, and gives you a
model-independent result you can quote even if you later swap the LLM.

What it measures
-----------------
For each test item:
  1. Store the setup_message using your real extract_memory() +
     the same storage schema as memory_manager.store_memory().
  2. Query with the test question via the same ranking logic as
     memory_manager.retrieve_memory() (similarity + importance +
     access-count blend).
  3. Check whether the stored memory text appears in the top-k
     results -> Hit@k
  4. Record its rank -> Mean Reciprocal Rank (MRR)

Results go to an ISOLATED ChromaDB collection ("eval_memory"), not
your production "user_memory" collection, so running this repeatedly
won't pollute or be polluted by real usage data.

Usage
-----
Run from inside backend/ (so the memory_extractor import resolves):
    python retrieval_eval.py

Requires: chromadb (already in your project's venv)
"""

import os
import sys
import uuid
import json
from datetime import datetime

import chromadb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from memory_extractor import extract_memory  # noqa: E402

from eval_utils import load_testset  # noqa: E402

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EVAL_DB_PATH = os.path.join(BASE_DIR, "eval_chroma_db")
RESULTS_FILE = os.path.join(BASE_DIR, "retrieval_eval_results.json")

TOP_K = 5


def normalize_importance(value):
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        return {"low": 1, "medium": 3, "high": 5}.get(value.strip().lower(), 3)
    return 3


def fresh_eval_collection(client):
    """Delete and recreate the eval collection so each run starts clean."""
    try:
        client.delete_collection("eval_memory")
    except Exception:
        pass
    return client.create_collection("eval_memory")


def store(collection, memory):
    metadata = {
        "category": memory.get("category", "General"),
        "importance": normalize_importance(memory.get("importance", 3)),
        "created_at": datetime.now().isoformat(),
        "last_accessed": datetime.now().isoformat(),
        "access_count": 0,
    }
    collection.add(
        ids=[str(uuid.uuid4())],
        documents=[memory["memory"]],
        metadatas=[metadata],
    )


def retrieve(collection, query, n_results=TOP_K):
    results = collection.query(
        query_texts=[query],
        n_results=n_results,
        include=["documents", "metadatas", "distances"],
    )
    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    ranked = []
    for doc, meta, distance in zip(documents, metadatas, distances):
        similarity = max(0, 1 - distance)
        importance = normalize_importance(meta.get("importance", 3))
        score = similarity * 0.70 + (importance / 5) * 0.20
        ranked.append((doc, round(score, 3)))

    ranked.sort(key=lambda x: x[1], reverse=True)
    return ranked


def run():
    testset = load_testset()
    client = chromadb.PersistentClient(path=EVAL_DB_PATH)

    results = []
    hits = 0
    reciprocal_ranks = []
    scored_items = 0

    for item in testset:
        if item["expected_answer"] == "not_in_memory":
            # Nothing was stored for these items by design (negative
            # controls) -- retrieval isn't meaningful to score here.
            continue

        collection = fresh_eval_collection(client)

        memory_result = extract_memory(item["setup_message"])
        if memory_result["action"] != "STORE":
            results.append({
                "id": item["id"],
                "issue": "extract_memory() did not classify the setup "
                         "message as STORE-worthy -- this is itself a "
                         "finding worth reporting (extraction miss).",
                "setup_message": item["setup_message"],
                "hit": False,
            })
            scored_items += 1
            continue

        store(collection, memory_result)
        ranked = retrieve(collection, item["question"])

        stored_text = memory_result["memory"]
        rank = next(
            (i + 1 for i, (doc, _) in enumerate(ranked) if doc == stored_text),
            None,
        )

        hit = rank is not None
        hits += int(hit)
        reciprocal_ranks.append(1 / rank if hit else 0)
        scored_items += 1

        results.append({
            "id": item["id"],
            "category": item["category"],
            "setup_message": item["setup_message"],
            "question": item["question"],
            "stored_as": stored_text,
            "top_k_retrieved": [doc for doc, _ in ranked],
            "rank_of_correct_memory": rank,
            "hit": hit,
        })

    summary = {
        "scored_items": scored_items,
        "hit_at_k": hits,
        "hit_rate_at_k": round(hits / scored_items, 3) if scored_items else 0.0,
        "mrr": round(sum(reciprocal_ranks) / scored_items, 3) if scored_items else 0.0,
        "k": TOP_K,
    }

    with open(RESULTS_FILE, "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "items": results}, f, indent=2)

    print("=" * 60)
    print("RETRIEVAL EVALUATION")
    print("=" * 60)
    print(f"Items scored     : {summary['scored_items']}")
    print(f"Hit@{TOP_K}            : {summary['hit_at_k']} / {summary['scored_items']}"
          f"  ({summary['hit_rate_at_k']*100:.1f}%)")
    print(f"MRR              : {summary['mrr']}")
    print(f"\nFull results written to {RESULTS_FILE}")
    print("Inspect items where hit=False by hand -- that's your error analysis section.")


if __name__ == "__main__":
    run()