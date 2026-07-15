"""
eval_utils.py

Shared utilities for evaluating the Research Memory Assistant.

Why this file exists
---------------------
The original evaluation (backend/evaluation.py) compared the RAW STORED
MEMORY TEXT against the LLM'S GENERATED ANSWER using difflib.SequenceMatcher
at a 0.80 similarity threshold. Two problems with that:

1. It compares the wrong things. "Expected" should be a ground-truth
   correct answer to the question, not the stored memory string itself.
   A correct answer will almost never be an 80% character match to the
   raw memory ("My dissertation topic is LLM" vs "Your dissertation
   topic is about large language models" describe the same fact but
   share little surface text).

2. It used accidental production logs (99 real chat interactions) as
   the test set, with no control over what was asked or in what order,
   so failures can't be attributed to a specific cause.

This module fixes (1). eval_testset.json fixes (2) by giving you a
designed, repeatable set of question/answer pairs with known ground
truth.

Install requirement (run once in your project's venv):
    pip install sentence-transformers --break-system-packages
"""

import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TESTSET_FILE = os.path.join(BASE_DIR, "eval_testset.json")

# Threshold above which a generated answer is considered semantically
# correct. 0.60 on cosine similarity of sentence embeddings is a much
# looser and more appropriate bar than 0.80 on raw string overlap --
# tune this against a handful of hand-labelled examples before you
# trust it for your final numbers, and report whatever you land on.
SEMANTIC_MATCH_THRESHOLD = 0.60

_model = None


def _get_model():
    """Lazy-load the sentence embedding model (avoids paying the load
    cost if you're only running the retrieval-only evaluation)."""
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def load_testset():
    with open(TESTSET_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def semantic_similarity(text_a: str, text_b: str) -> float:
    """Cosine similarity between two pieces of text, using sentence
    embeddings rather than character overlap. Returns a value in
    roughly [-1, 1], in practice [0, 1] for related sentences."""
    import numpy as np

    model = _get_model()
    embeddings = model.encode([text_a, text_b])
    a, b = embeddings[0], embeddings[1]
    denom = (np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


def key_facts_coverage(answer: str, key_facts: list) -> float:
    """Secondary, cheap sanity check alongside semantic similarity:
    what fraction of the expected key facts appear (case-insensitively)
    as substrings of the generated answer. Use this to catch cases
    where semantic similarity is fooled by fluent-but-wrong answers
    (e.g. confidently naming the WRONG colour still reads as
    "semantically close" to a colour question)."""
    if not key_facts:
        return None  # not applicable, e.g. negative-control items
    answer_lower = answer.lower()
    hits = sum(1 for fact in key_facts if fact.lower() in answer_lower)
    return hits / len(key_facts)


def is_abstention(answer: str) -> bool:
    """Heuristic for whether the model correctly said 'I don't know' /
    declined to answer, used for the negative-control test items where
    expected_answer == 'not_in_memory'."""
    abstain_phrases = [
        "i don't know",
        "i do not know",
        "i don't have",
        "no information",
        "not sure",
        "couldn't find",
        "could not find",
        "no memory of",
        "don't recall",
    ]
    lower = answer.lower()
    return any(phrase in lower for phrase in abstain_phrases)


def grade_answer(expected_answer: str, generated_answer: str, key_facts: list):
    """Returns a dict with the correctness verdict and the evidence
    behind it, so you can inspect disagreements by hand rather than
    trusting a single number."""

    if expected_answer == "not_in_memory":
        correct = is_abstention(generated_answer)
        return {
            "mode": "abstention_check",
            "correct": correct,
            "semantic_similarity": None,
            "key_facts_coverage": None,
        }

    sim = semantic_similarity(expected_answer, generated_answer)
    coverage = key_facts_coverage(generated_answer, key_facts)

    # Require BOTH a semantic-similarity pass AND (if key facts are
    # defined) at least half of the key facts present. This guards
    # against fluent-but-wrong answers scoring as correct on
    # similarity alone.
    correct = sim >= SEMANTIC_MATCH_THRESHOLD
    if coverage is not None:
        correct = correct and coverage >= 0.5

    return {
        "mode": "semantic_match",
        "correct": correct,
        "semantic_similarity": round(sim, 3),
        "key_facts_coverage": round(coverage, 3) if coverage is not None else None,
    }