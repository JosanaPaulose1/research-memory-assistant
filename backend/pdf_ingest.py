import os
import chromadb

from pdf_parser import extract_text
from chunker import chunk_text

# ==========================================
# CHROMADB
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

client = chromadb.PersistentClient(
    path=os.path.join(BASE_DIR, "..", "chroma_db")
)

collection = client.get_or_create_collection(
    name="research_papers"
)


# ==========================================
# PDF INGESTION
# ==========================================

def ingest_pdf(pdf_path):

    text = extract_text(pdf_path)

    if not text.strip():

        print("No text found in PDF.")

        return 0

    chunks = chunk_text(text)

    if not chunks:

        print("No chunks generated.")

        return 0

    pdf_name = os.path.basename(pdf_path)

    print(f"\n========== INGESTING PDF ==========")
    print(f"Paper : {pdf_name}")
    print(f"Chunks: {len(chunks)}")

    # Remove previous version if uploaded again
    try:

        existing = collection.get(

            where={"paper": pdf_name}

        )

        if existing.get("ids"):

            collection.delete(

                ids=existing["ids"]

            )

            print("Old indexed version removed.")

    except Exception as e:

        print(f"Warning: {e}")

    ids = []

    documents = []

    metadatas = []

    for i, chunk in enumerate(chunks):

        ids.append(

            f"{pdf_name}_chunk_{i}"

        )

        documents.append(chunk)

        metadatas.append({

            "paper": pdf_name,

            "chunk_number": i

        })

    collection.add(

        ids=ids,

        documents=documents,

        metadatas=metadatas

    )

    print(f"Stored {len(ids)} chunks successfully.")

    return len(chunks)