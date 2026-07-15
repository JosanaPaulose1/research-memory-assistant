import os
import chromadb

# This MUST match main.py's path logic exactly:
# BASE_DIR = backend/, then go UP one level, then into chroma_db.
# (My previous version of this script dropped the ".." by mistake,
# which pointed at the wrong folder and caused PersistentClient to
# silently create a new, empty chroma_db inside backend/ instead of
# finding your real one at the project root.)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CHROMA_PATH = os.path.join(BASE_DIR, "..", "chroma_db")

client = chromadb.PersistentClient(path=CHROMA_PATH)

try:
    client.delete_collection("user_memory")
    print(f"User memory deleted. (chroma_db path used: {os.path.abspath(CHROMA_PATH)})")
except Exception as e:
    print(f"Could not delete collection at {os.path.abspath(CHROMA_PATH)}: {e}")