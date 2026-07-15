import os
import re

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEXT_FILE = os.path.join(BASE_DIR, "paper_text.txt")


def chunk_text(text: str, chunk_size: int = 1000):

    if not text:
        return []

    text = text.strip()

    sentences = re.split(r'(?<=[.!?])\s+', text)

    chunks = []
    current_chunk = ""

    for sentence in sentences:

        if len(current_chunk) + len(sentence) <= chunk_size:

            current_chunk += " " + sentence

        else:

            if current_chunk.strip():
                chunks.append(current_chunk.strip())

            current_chunk = sentence

    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    return chunks


if __name__ == "__main__":

    if not os.path.exists(TEXT_FILE):

        print("paper_text.txt not found.")

    else:

        with open(TEXT_FILE, "r", encoding="utf-8") as f:
            text = f.read()

        chunks = chunk_text(text)

        print(f"\nTotal Chunks: {len(chunks)}")

        for i, chunk in enumerate(chunks[:3]):

            print(f"\n===== CHUNK {i + 1} =====\n")

            print(chunk[:500])