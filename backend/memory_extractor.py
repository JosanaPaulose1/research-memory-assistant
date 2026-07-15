import re

# ==========================================
# IMPORTANCE LEVELS
# ==========================================

HIGH = 5
MEDIUM = 3
LOW = 1


# ==========================================
# CHANGE LOG (for your dissertation Chapter 3 / error analysis)
# ==========================================
# 1. Greeting prefixes ("Hi, I am X" / "Hello I am X") were not
#    stripped, so a greeting before a name statement caused the
#    entire message to fall through every rule and be IGNOREd.
#    Fix: strip a leading greeting before matching.
#
# 2. "i am from ..." and "i am <N> years old" were being caught by
#    the generic "i am <name>" rule BEFORE their own more specific
#    rules ran, because the specific rules appeared later in the
#    original file. E.g. "I am from Edinburgh" was being stored as
#    the user's NAME being "from Edinburgh".
#    Fix: check the more specific "i am ..." patterns first, and
#    only fall back to name-capture if none of them match.
#
# 3. "if "my project" in lower" and similar matched the phrase
#    ANYWHERE in the message, not just when it was the subject.
#    This is the same class of bug you already found and fixed for
#    "my dissertation" (previously also a substring-anywhere check).
#    Fix: use startswith for these, consistent with the dissertation
#    fix. Trade-off, documented here: this means a message like
#    "I want to talk about my project" will no longer be filed under
#    Project Goal -- it will fall through to IGNORE or another rule.
#    This is a known limitation of keyword/prefix-based extraction
#    and is worth naming explicitly as future work (e.g. an LLM-based
#    or ML-based classifier would handle this more robustly).
#
# 4. Several blocks were duplicated verbatim (the "i am using"
#    Software block, and the "i like / i love / i prefer / my
#    favourite" Preference blocks each appeared twice). Harmless but
#    dead code -- removed for clarity.
# ==========================================


GREETING_PREFIX = re.compile(r"^(hi|hello|hey)[,!.\s]+", re.IGNORECASE)

# Common conversational lead-ins that otherwise defeat the startswith()
# rules below. E.g. "Actually my favourite colour is yellow" was being
# silently IGNOREd because it doesn't start with "my favourite" --
# same root cause as the greeting-prefix bug, different trigger word.
# Found during manual testing (see dissertation Chapter 4).
PREAMBLE_PREFIX = re.compile(
    r"^(actually|well|so|also|wait|no wait|by the way|oh|um|uh)[,!.\s]+",
    re.IGNORECASE
)


def extract_memory(user_message):

    text = user_message.strip()

    if not text:
        return {"action": "IGNORE"}

    # --- Fix 1: strip a leading greeting before anything else ---
    text = GREETING_PREFIX.sub("", text).strip()
    # --- Fix (this session): also strip conversational preamble words ---
    text = PREAMBLE_PREFIX.sub("", text).strip()
    if not text:
        return {"action": "IGNORE"}

    lower = text.lower()

    # ==========================================
    # IGNORE QUESTIONS
    # ==========================================

    question_starters = [
        "what", "who", "where", "when", "why", "how",
        "can", "could", "would", "should",
        "is", "are", "do", "does", "did", "will",
        "explain", "describe", "summarize", "summarise"
    ]

    if text.endswith("?"):
        return {"action": "IGNORE"}

    if any(lower.startswith(word + " ") for word in question_starters):
        return {"action": "IGNORE"}

    # ==========================================
    # USER NAME (explicit "my name is ...")
    # ==========================================

    if lower.startswith("my name is"):
        name = re.sub(r"(?i)^my name is\s*", "", text).strip()
        if name:
            return {
                "action": "STORE",
                "category": "User Name",
                "memory": f"My name is {name}",
                "importance": HIGH
            }

    # ==========================================
    # "I AM ..." -- specific patterns MUST be checked before the
    # generic name-capture fallback below (Fix 2).
    # ==========================================

    if lower.startswith("i am "):

        # -- i am using <tool/software> --
        if lower.startswith("i am using"):
            return {
                "action": "STORE",
                "category": "Software",
                "memory": text,
                "importance": HIGH
            }

        # -- i am studying / working / currently / doing --
        # (these describe activity, not identity -- don't treat as a name)
        non_name_prefixes = [
            "i am studying",
            "i am working",
            "i am currently",
            "i am doing",
        ]
        if any(lower.startswith(p) for p in non_name_prefixes):
            # Not specifically categorised elsewhere -- fall through
            # to IGNORE rather than mis-filing as a name. If you want
            # these captured, add a dedicated category here.
            pass

        # -- i am from <place> --
        elif lower.startswith("i am from"):
            return {
                "action": "STORE",
                "category": "Location",
                "memory": text,
                "importance": MEDIUM
            }

        # -- i am <N> years old --
        elif "years old" in lower:
            return {
                "action": "STORE",
                "category": "Personal",
                "memory": text,
                "importance": MEDIUM
            }

        # -- fallback: generic "i am <name>" --
        else:
            name = text[5:].strip()
            if name:
                return {
                    "action": "STORE",
                    "category": "User Name",
                    "memory": f"My name is {name}",
                    "importance": HIGH
                }

    # ==========================================
    # DISSERTATION
    # ==========================================

    if lower.startswith("my dissertation"):
        topic = re.sub(
            r"(?i)my dissertation\s*(topic)?\s*(is|about|focuses on|investigates|proposes)?",
            "",
            text
        ).strip()
        return {
            "action": "STORE",
            "category": "Dissertation Topic",
            "memory": f"My dissertation topic is {topic}",
            "importance": HIGH
        }

    # ==========================================
    # PROJECT  (Fix 3: startswith instead of "in lower")
    # ==========================================

    if lower.startswith("my project"):
        project = re.sub(
            r"(?i)my project\s*(is|focuses on|aims to|involves|uses|includes)?",
            "",
            text
        ).strip()
        return {
            "action": "STORE",
            "category": "Project Goal",
            "memory": f"My project {project}",
            "importance": HIGH
        }

    # ==========================================
    # SUPERVISOR
    # ==========================================

    if "my supervisor" in lower:
        return {
            "action": "STORE",
            "category": "Supervisor Feedback",
            "memory": text,
            "importance": HIGH
        }

    # ==========================================
    # UNIVERSITY / EDUCATION
    # ==========================================

    if "university" in lower:
        return {
            "action": "STORE",
            "category": "Education",
            "memory": text,
            "importance": HIGH
        }

    if lower.startswith("i study"):
        return {
            "action": "STORE",
            "category": "Education",
            "memory": text,
            "importance": MEDIUM
        }

    # ==========================================
    # RESEARCH PAPERS
    # ==========================================

    if lower.startswith("i uploaded"):
        return {
            "action": "STORE",
            "category": "Research Papers",
            "memory": text,
            "importance": MEDIUM
        }

    # ==========================================
    # PREFERENCES (deduplicated -- Fix 4)
    # ==========================================

    preference_prefixes = [
        "i like", "i love", "i prefer", "i enjoy", "i hate",
        "my favourite", "my favorite",
    ]
    if any(lower.startswith(p) for p in preference_prefixes):
        return {
            "action": "STORE",
            "category": "Preference",
            "memory": text,
            "importance": MEDIUM
        }

    # ==========================================
    # RELATIONSHIPS
    # ==========================================

    relationship_words = ["friend", "boyfriend", "girlfriend", "wife", "husband", "partner"]
    if any(word in lower for word in relationship_words):
        return {
            "action": "STORE",
            "category": "Relationship",
            "memory": text,
            "importance": MEDIUM
        }

    # ==========================================
    # FAMILY
    # ==========================================

    family_words = ["mother", "father", "brother", "sister", "parents"]
    if any(word in lower for word in family_words):
        return {
            "action": "STORE",
            "category": "Family",
            "memory": text,
            "importance": MEDIUM
        }

    # ==========================================
    # OCCUPATION
    # ==========================================

    if lower.startswith("i work"):
        return {
            "action": "STORE",
            "category": "Occupation",
            "memory": text,
            "importance": MEDIUM
        }

    # ==========================================
    # LOCATION
    # ==========================================

    if lower.startswith("i live in"):
        return {
            "action": "STORE",
            "category": "Location",
            "memory": text,
            "importance": MEDIUM
        }

    # ==========================================
    # CURRENT WORK
    # ==========================================

    if lower.startswith("i am working on"):
        return {
            "action": "STORE",
            "category": "Current Work",
            "memory": text,
            "importance": HIGH
        }

    # ==========================================
    # GOALS / PLANS
    # ==========================================

    if lower.startswith("i want"):
        return {
            "action": "STORE",
            "category": "Goal",
            "memory": text,
            "importance": HIGH
        }

    if lower.startswith("i plan to"):
        return {
            "action": "STORE",
            "category": "Future Plan",
            "memory": text,
            "importance": HIGH
        }

    # ==========================================
    # HOBBIES
    # ==========================================

    if lower.startswith("my hobby is") or lower.startswith("my hobbies are"):
        return {
            "action": "STORE",
            "category": "Hobby",
            "memory": text,
            "importance": LOW
        }

    # ==========================================
    # SKILLS
    # ==========================================

    if lower.startswith("i know") or lower.startswith("i can"):
        return {
            "action": "STORE",
            "category": "Skill",
            "memory": text,
            "importance": MEDIUM
        }

    # ==========================================
    # EXPERIENCE
    # ==========================================

    if lower.startswith("i have experience"):
        return {
            "action": "STORE",
            "category": "Experience",
            "memory": text,
            "importance": MEDIUM
        }

    # ==========================================
    # ACHIEVEMENTS
    # ==========================================

    if lower.startswith("i achieved") or lower.startswith("i won"):
        return {
            "action": "STORE",
            "category": "Achievement",
            "memory": text,
            "importance": HIGH
        }

    # ==========================================
    # DEADLINES
    # ==========================================

    if lower.startswith("my deadline"):
        return {
            "action": "STORE",
            "category": "Deadline",
            "memory": text,
            "importance": HIGH
        }

    # ==========================================
    # BIRTHDAY
    # ==========================================

    if lower.startswith("my birthday"):
        return {
            "action": "STORE",
            "category": "Birthday",
            "memory": text,
            "importance": MEDIUM
        }

    # ==========================================
    # PETS
    # ==========================================

    if "my dog" in lower or "my cat" in lower or "my pet" in lower:
        return {
            "action": "STORE",
            "category": "Pet",
            "memory": text,
            "importance": LOW
        }

    # ==========================================
    # PROJECT / SOFTWARE (tech stack statements)
    # ==========================================

    tech_prefixes = [
        "my backend uses", "my frontend uses",
        "my project uses", "my project includes",
        "my system uses",
    ]
    if any(lower.startswith(p) for p in tech_prefixes):
        return {
            "action": "STORE",
            "category": "Software",
            "memory": text,
            "importance": HIGH
        }

    # ==========================================
    # DEFAULT
    # ==========================================

    return {"action": "IGNORE"}