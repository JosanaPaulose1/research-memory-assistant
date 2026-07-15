import os
import uuid
import chromadb
from datetime import datetime

# ==========================================
# CHROMADB
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

client = chromadb.PersistentClient(
    path=os.path.join(BASE_DIR, "..", "chroma_db")
)

memory_collection = client.get_or_create_collection(
    name="user_memory"
)

# Fallback bucket for any request that doesn't send a user_id (e.g.
# an old client, a script calling store_memory directly, or a request
# made before the frontend fix was deployed). Keeps things working
# rather than crashing, while still keeping this traffic separate
# from real, identified users.
DEFAULT_USER_ID = "default_user"

# ==========================================
# SINGLETON CATEGORIES
# ==========================================
# Categories where only ONE current value should exist PER USER at a
# time. A new fact in one of these categories REPLACES the old one
# for THAT user, instead of being added alongside it.
#
# History: originally this replaced the old value globally, with no
# concept of "user" at all -- meaning every person who ever used the
# app shared one pool of memories, and a new name from one test user
# would silently overwrite a different user's name. This was found
# during manual testing (see dissertation Chapter 4): storing
# "Ritesh" as a name returned a completely different, previously
# stored name ("Sahil") on the very next question, because both were
# sitting in the same undifferentiated collection. The user_id
# scoping below (added at the same time as this comment) fixes that:
# replacement now only happens within the same user_id's own memories.
#
# Trade-off, worth documenting: this still assumes at most one
# current value per category ever makes sense for a given user.
# That's true for Name/University/Dissertation Topic, but NOT for
# categories like Preference, Skill, or Pet, where a person can
# genuinely have several. Those are deliberately left OUT of this set
# so they keep accumulating as before.

SINGLETON_CATEGORIES = {
    "User Name",
    "Dissertation Topic",
    "Education",
    "Location",
}

# ==========================================
# TOPIC-SCOPED SINGLETON MATCHING
# ==========================================
# "Preference" deliberately is NOT in SINGLETON_CATEGORIES above,
# because that category covers several unrelated kinds of statement
# ("I like to sing", "my favourite colour is X", "I prefer working
# late"). Making the whole category a singleton would mean stating a
# favourite colour silently deletes an unrelated stored preference
# like "I like to sing" -- confirmed during testing, and rejected as
# too broad a side effect.
#
# Instead, for Preference-category memories specifically, a new
# memory only replaces an OLD one that shares enough of the same
# leading phrase (e.g. both start with "my favourite colour"), so
# unrelated preferences aren't touched.

def _topic_key(text):
    """First 3 words, lowercased, used as a coarse 'same topic' check.
    e.g. 'my favourite colour is yellow' -> 'my favourite colour'
         'my favourite colour is red'    -> 'my favourite colour'  (matches)
         'i like to sing'                -> 'i like to'            (different)
    """
    words = text.strip().lower().split()
    return " ".join(words[:3])

# ==========================================
# IMPORTANCE NORMALIZATION
# ==========================================

def normalize_importance(value):

    if isinstance(value, int):
        return value

    if isinstance(value, float):
        return int(value)

    if isinstance(value, str):

        value = value.strip().lower()

        mapping = {

            "low": 1,

            "medium": 3,

            "high": 5

        }

        return mapping.get(value, 3)

    return 3


# ==========================================
# STORE MEMORY
# ==========================================

def store_memory(memory, user_id=None):

    user_id = user_id or DEFAULT_USER_ID

    # Only look at THIS user's existing memories from here on --
    # this is what stops different users' facts from colliding.
    existing = memory_collection.get(
        where={"user_id": user_id}
    )

    documents = existing.get("documents", [])

    if memory["memory"] in documents:

        print("⚠ Memory already exists.")

        return False

    category = memory.get("category", "General")

    # --- Singleton-category replacement, scoped to this user ---
    if category in SINGLETON_CATEGORIES:

        all_docs = existing.get("documents", [])
        all_ids = existing.get("ids", [])
        all_meta = existing.get("metadatas", [])

        ids_to_delete = [
            mem_id
            for mem_id, doc, meta in zip(all_ids, all_docs, all_meta)
            if meta.get("category") == category
        ]

        if ids_to_delete:
            memory_collection.delete(ids=ids_to_delete)
            print(
                f"🔄 Replaced {len(ids_to_delete)} old '{category}' "
                f"memor{'y' if len(ids_to_delete) == 1 else 'ies'} "
                f"for user '{user_id}' with the new one."
            )

    # --- Topic-scoped replacement for Preference only ---
    elif category == "Preference":

        all_docs = existing.get("documents", [])
        all_ids = existing.get("ids", [])
        all_meta = existing.get("metadatas", [])

        new_topic = _topic_key(memory["memory"])

        ids_to_delete = [
            mem_id
            for mem_id, doc, meta in zip(all_ids, all_docs, all_meta)
            if meta.get("category") == "Preference"
            and _topic_key(doc) == new_topic
        ]

        if ids_to_delete:
            memory_collection.delete(ids=ids_to_delete)
            print(
                f"🔄 Replaced {len(ids_to_delete)} old same-topic "
                f"Preference memor{'y' if len(ids_to_delete) == 1 else 'ies'} "
                f"for user '{user_id}' with the new one "
                f"(topic: '{new_topic}')."
            )

    metadata = {

        "category": category,

        "importance": normalize_importance(

            memory.get("importance", 3)

        ),

        "created_at": datetime.now().isoformat(),

        "last_accessed": datetime.now().isoformat(),

        "access_count": 0,

        "user_id": user_id

    }

    memory_collection.add(

        ids=[str(uuid.uuid4())],

        documents=[memory["memory"]],

        metadatas=[metadata]

    )

    print(f"✅ Stored Memory for '{user_id}': {memory['memory']}")

    return True


# ==========================================
# RETRIEVE MEMORY
# ==========================================

def retrieve_memory(query, user_id=None, n_results=5):

    user_id = user_id or DEFAULT_USER_ID

    results = memory_collection.query(

        query_texts=[query],

        n_results=20,

        where={"user_id": user_id},

        include=[

            "documents",

            "metadatas",

            "distances"

        ]

    )

    documents = results.get("documents", [[]])[0]

    if not documents:

        return []

    metadatas = results.get("metadatas", [[]])[0]

    distances = results.get("distances", [[]])[0]

    ids = results.get("ids", [[]])[0]

    ranked = []

    for memory_id, doc, meta, distance in zip(

        ids,

        documents,

        metadatas,

        distances

    ):

        similarity = max(0, 1 - distance)

        importance = normalize_importance(

            meta.get("importance", 3)

        )

        access_count = int(

            meta.get("access_count", 0)

        )

        score = (

            similarity * 0.70 +

            (importance / 5) * 0.20 +

            min(access_count / 10, 1.0) * 0.10

        )

        meta["last_accessed"] = datetime.now().isoformat()

        meta["access_count"] = access_count + 1

        try:

            memory_collection.update(

                ids=[memory_id],

                metadatas=[meta]

            )

        except Exception:

            pass

        ranked.append({

            "memory": doc,

            "score": round(score, 3),

            "importance": importance,

            "category": meta.get("category", "General"),

            "created_at": meta.get("created_at", ""),

            "last_accessed": meta.get("last_accessed", ""),

            "access_count": meta.get("access_count", 0)

        })

    ranked.sort(

        key=lambda x: x["score"],

        reverse=True

    )

    unique = []

    seen = set()

    for item in ranked:

        if item["memory"] not in seen:

            seen.add(item["memory"])

            unique.append(item)

    return unique[:n_results]
# ==========================================
# GET ALL MEMORIES
# ==========================================

def get_all_memories(user_id=None):

    if user_id:
        return memory_collection.get(where={"user_id": user_id})

    # No user_id given -- returns everyone's memories. Used by the
    # /memory debug endpoint; fine for a single-developer prototype,
    # but worth scoping too if this is ever exposed beyond you.
    return memory_collection.get()


# ==========================================
# DELETE MEMORY
# ==========================================

def delete_memory(memory_text, user_id=None):

    where = {"user_id": user_id} if user_id else None

    results = memory_collection.get(where=where) if where else memory_collection.get()

    ids = results.get("ids", [])

    docs = results.get("documents", [])

    for memory_id, doc in zip(ids, docs):

        if doc == memory_text:

            memory_collection.delete(

                ids=[memory_id]

            )

            print(f"🗑 Deleted Memory: {memory_text}")

            return True

    return False


# ==========================================
# CLEAR MEMORY
# ==========================================

def clear_memory(user_id=None):

    where = {"user_id": user_id} if user_id else None

    results = memory_collection.get(where=where) if where else memory_collection.get()

    ids = results.get("ids", [])

    if ids:

        memory_collection.delete(ids=ids)

        print("✅ Memories deleted.")

        return True

    return False


# ==========================================
# MEMORY COUNT
# ==========================================

def memory_count(user_id=None):

    where = {"user_id": user_id} if user_id else None

    results = memory_collection.get(where=where) if where else memory_collection.get()

    return len(results.get("ids", []))


# ==========================================
# MEMORY STATISTICS
# ==========================================

def memory_statistics(user_id=None):

    where = {"user_id": user_id} if user_id else None

    results = memory_collection.get(where=where) if where else memory_collection.get()

    docs = results.get("documents", [])

    metadata = results.get("metadatas", [])

    categories = {}

    importance_levels = {}

    for meta in metadata:

        category = meta.get("category", "General")

        importance = normalize_importance(

            meta.get("importance", 3)

        )

        categories[category] = categories.get(category, 0) + 1

        importance_levels[importance] = importance_levels.get(importance, 0) + 1

    return {

        "total_memories": len(docs),

        "categories": categories,

        "importance_distribution": importance_levels

    }