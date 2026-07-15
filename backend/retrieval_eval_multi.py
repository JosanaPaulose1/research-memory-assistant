"""
retrieval_eval_multi.py

Same purpose as retrieval_eval.py, but tests the REALISTIC condition:
all 18 facts are stored together in one memory collection FIRST, then
each question is asked against that shared pool. This means the
correct memory has to be found among distractors, unlike the original
script which only ever had one fact in the store at a time.

Expect a lower, more informative Hit@k / MRR than the 100% / 1.0 you
got from the single-memory version. That's not a bad result -- it's
the more honest one, and the gap between the two numbers (single vs.
multi) is itself a finding worth reporting.

Usage: same as retrieval_eval.py -- copy into backend/, run from there.
    python retrieval_eval_multi.py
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
EVAL_DB_PATH = os.path.join(BASE_DIR, "eval_chroma_db_multi")
RESULTS_FILE = os.path.join(BASE_DIR, "retrieval_eval_multi_results.json")

TOP_K = 5


def normalize_importance(value):
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        return {"low": 1, "medium": 3, "high": 5}.get(value.strip().lower(), 3)
    return 3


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

    try:
        client.delete_collection("eval_memory_multi")
    except Exception:
        pass
    collection = client.create_collection("eval_memory_multi")

    # --- Phase 1: store ALL facts together first ---
    stored_map = {}  # item id -> stored text
    for item in testset:
        if item["expected_answer"] == "not_in_memory":
            continue  # negative controls: nothing to store by design
        memory_result = extract_memory(item["setup_message"])
        if memory_result["action"] != "STORE":
            stored_map[item["id"]] = None  # extraction miss, tracked below
            continue
        store(collection, memory_result)
        stored_map[item["id"]] = memory_result["memory"]

    # --- Phase 2: query against the shared pool ---
    results = []
    hits = 0
    reciprocal_ranks = []
    scored_items = 0

    for item in testset:
        if item["expected_answer"] == "not_in_memory":
            continue

        stored_text = stored_map.get(item["id"])
        scored_items += 1

        if stored_text is None:
            results.append({
                "id": item["id"],
                "issue": "extract_memory() did not classify this as "
                         "STORE-worthy -- excluded from the memory pool "
                         "entirely, so retrieval could not succeed.",
                "hit": False,
            })
            reciprocal_ranks.append(0)
            continue

        ranked = retrieve(collection, item["question"])
        rank = next(
            (i + 1 for i, (doc, _) in enumerate(ranked) if doc == stored_text),
            None,
        )
        hit = rank is not None
        hits += int(hit)
        reciprocal_ranks.append(1 / rank if hit else 0)

        results.append({
            "id": item["id"],
            "category": item["category"],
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
        "total_memories_in_pool": len(
            [v for v in stored_map.values() if v is not None]
        ),
    }

    with open(RESULTS_FILE, "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "items": results}, f, indent=2)

    print("=" * 60)
    print("MULTI-MEMORY RETRIEVAL EVALUATION (realistic condition)")
    print("=" * 60)
    print(f"Memories in pool : {summary['total_memories_in_pool']}")
    print(f"Items scored     : {summary['scored_items']}")
    print(f"Hit@{TOP_K}            : {summary['hit_at_k']} / {summary['scored_items']}"
          f"  ({summary['hit_rate_at_k']*100:.1f}%)")
    print(f"MRR              : {summary['mrr']}")
    print(f"\nFull results written to {RESULTS_FILE}")
    print("Compare this Hit@k/MRR to your single-memory retrieval_eval.py result --")
    print("the gap between them IS the finding.")


if __name__ == "__main__":
    run()           