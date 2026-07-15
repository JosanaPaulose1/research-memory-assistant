import os
import json
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CONVERSATION_FOLDER = os.path.join(
    BASE_DIR,
    "..",
    "conversations"
)

os.makedirs(CONVERSATION_FOLDER, exist_ok=True)

# ==========================================
# TITLE SELECTION
# ==========================================
# Previously the title was always the first user message, verbatim.
# Since test/real conversations often open with a greeting ("Hi"),
# every such conversation ended up titled "Hi" in the sidebar --
# not useful for telling conversations apart. Fix: skip greetings
# (matching the same list main.py treats as greetings) and use the
# first substantive message instead.

GREETINGS = {
    "hi", "hello", "hey", "good morning", "good evening"
}


def _pick_title(messages):

    for message in messages:

        if message.get("role") != "user":
            continue

        content = (message.get("content") or "").strip()

        if not content:
            continue

        if content.lower() in GREETINGS:
            continue

        title = content[:40]

        if len(content) > 40:
            title += "..."

        return title

    return "New Chat"


# ==========================================
# SAVE / UPDATE
# ==========================================

def save_conversation(messages, conversation_id=None):

    if conversation_id is None:
        conversation_id = str(int(time.time()))

    title = _pick_title(messages)

    conversation = {

        "id": conversation_id,

        "title": title,

        "messages": messages

    }

    path = os.path.join(

        CONVERSATION_FOLDER,

        f"{conversation_id}.json"

    )

    with open(path, "w", encoding="utf-8") as f:

        json.dump(

            conversation,

            f,

            indent=4,

            ensure_ascii=False

        )

    return conversation_id


# ==========================================
# LIST
# ==========================================

def get_conversations():

    chats = []

    for file in os.listdir(CONVERSATION_FOLDER):

        if not file.endswith(".json"):
            continue

        path = os.path.join(CONVERSATION_FOLDER, file)

        try:

            with open(path, encoding="utf-8") as f:

                data = json.load(f)

                chats.append({

                    "id": data.get("id"),

                    "title": data.get("title", "New Chat")

                })

        except Exception:

            continue

    chats.sort(

        key=lambda x: int(x["id"]),

        reverse=True

    )

    return chats


# ==========================================
# LOAD
# ==========================================

def load_conversation(conversation_id):

    path = os.path.join(

        CONVERSATION_FOLDER,

        f"{conversation_id}.json"

    )

    if not os.path.exists(path):

        return None

    try:

        with open(path, encoding="utf-8") as f:

            return json.load(f)

    except Exception:

        return None


# ==========================================
# DELETE
# ==========================================

def delete_conversation(conversation_id):

    path = os.path.join(

        CONVERSATION_FOLDER,

        f"{conversation_id}.json"

    )

    if os.path.exists(path):

        os.remove(path)

        return True

    return False