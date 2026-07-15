"""
prepare_review_csv.py

Turns your evaluation_results.json log into a CSV you can open in
Excel / Google Sheets, with Question and Answer already filled in.
You only need to type into the "Label" and "Notes" columns.

This does NOT judge correctness for you -- that's still your job,
because it requires reading and judgement. It just saves the
copy-pasting.

Usage:
    python prepare_review_csv.py

Then open review.csv and fill in Label for each row using one of:
    correct       -- got the right fact right
    memory-miss   -- should have known a personal fact, didn't
    wrong-paper   -- talked about the wrong uploaded document
    made-up       -- confidently stated something that was never true
"""

import json
import csv
import os

INPUT_FILE = "evaluation_results.json"
OUTPUT_FILE = "review.csv"


def truncate(text, max_len=300):
    text = (text or "").replace("\n", " ").strip()
    if len(text) > max_len:
        return text[:max_len] + " ...[truncated]"
    return text


def main():
    if not os.path.exists(INPUT_FILE):
        print(f"Could not find {INPUT_FILE} in this folder.")
        return

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["#", "Question", "Answer", "Label", "Notes"])
        for i, entry in enumerate(data, start=1):
            question = truncate(entry.get("question", ""))
            answer = truncate(entry.get("retrieved", ""))
            writer.writerow([i, question, answer, "", ""])

    print(f"Done. Wrote {len(data)} rows to {OUTPUT_FILE}.")


if __name__ == "__main__":
    main()