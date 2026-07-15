import json
import os
from datetime import datetime
from difflib import SequenceMatcher

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

FILE = os.path.join(
    BASE_DIR,
    "evaluation_results.json"
)


# ==========================================
# SAVE MEMORY RECALL
# ==========================================

def save_recall(question, expected, retrieved):

    similarity = SequenceMatcher(

        None,

        expected.strip().lower(),

        retrieved.strip().lower()

    ).ratio()

    correct = similarity >= 0.80

    result = {

        "timestamp": datetime.now().isoformat(),

        "question": question,

        "expected": expected,

        "retrieved": retrieved,

        "similarity": round(similarity, 3),

        "correct": correct

    }

    data = []

    if os.path.exists(FILE):

        try:

            with open(FILE, "r", encoding="utf-8") as f:

                data = json.load(f)

        except Exception:

            data = []

    data.append(result)

    with open(FILE, "w", encoding="utf-8") as f:

        json.dump(

            data,

            f,

            indent=4,

            ensure_ascii=False

        )

    return correct


# ==========================================
# LOAD RESULTS
# ==========================================

def load_results():

    if not os.path.exists(FILE):

        return []

    try:

        with open(FILE, "r", encoding="utf-8") as f:

            return json.load(f)

    except Exception:

        return []


# ==========================================
# MEMORY RECALL ACCURACY
# ==========================================

def accuracy():

    data = load_results()

    if len(data) == 0:

        return 0.0

    correct = sum(

        1

        for item in data

        if item["correct"]

    )

    return round(

        (correct / len(data)) * 100,

        2

    )


# ==========================================
# EVALUATION SUMMARY
# ==========================================

def evaluation_summary():

    data = load_results()

    return {

        "total_questions": len(data),

        "correct": sum(

            1

            for item in data

            if item["correct"]

        ),

        "accuracy": accuracy()

    }