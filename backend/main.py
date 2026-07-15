from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware

import chromadb
import ollama
import shutil
import os
import time
import traceback

from pdf_ingest import ingest_pdf
from url_ingest import ingest_url

from memory_manager import (
    store_memory,
    retrieve_memory,
    get_all_memories,
    delete_memory
)

from memory_extractor import extract_memory

from prompt_builder import (
    build_prompt,
    build_comparison_prompt
)

from rag import (
    retrieve_documents,
    retrieve_multiple_documents,
    suggest_papers
)

from models import (
    ChatRequest,
    CompareRequest,
    URLRequest,
    ConversationRequest
)

from evaluation import (
    save_recall,
    accuracy
)

from conversation_manager import (
    save_conversation,
    get_conversations,
    load_conversation,
    delete_conversation
)

# ==========================================
# FASTAPI
# ==========================================

app = FastAPI(
    title="Research Memory Assistant",
    version="1.0"
)

# ==========================================
# CORS
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==========================================
# PATHS
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

UPLOAD_FOLDER = os.path.join(
    BASE_DIR,
    "..",
    "uploads"
)

TEMP_FOLDER = os.path.join(
    BASE_DIR,
    "..",
    "temp"
)

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(TEMP_FOLDER, exist_ok=True)

# ==========================================
# DATABASE
# ==========================================

client = chromadb.PersistentClient(
    path=os.path.join(BASE_DIR, "..", "chroma_db")
)

paper_collection = client.get_or_create_collection(
    name="research_papers"
)

memory_collection = client.get_or_create_collection(
    name="user_memory"
)

# ==========================================
# HOME
# ==========================================

@app.get("/")
def home():

    return {

        "status": "running",

        "application": "Research Memory Assistant",

        "version": "1.0"

    }

# ==========================================
# CHAT
# ==========================================
@app.post("/chat")
def chat(request: ChatRequest):

    try:

        start = time.time()

        question = request.message.strip()

        print("=" * 70)
        print("QUESTION:", question)
        print("SELECTED PAPER:", request.paper)
        print("COMPARE PAPERS:", request.compare_papers)
        print("MEMORY:", request.use_memory)
        print("USER ID:", request.user_id)

        # ==========================================
        # GREETING
        # ==========================================

        greetings = [

            "hi",
            "hello",
            "hey",
            "good morning",
            "good evening"

        ]

        if question.lower() in greetings:

            return {

                "answer": "Hello! I am your AI Research Assistant. Upload research papers and ask questions about them.",

                "sources": []

            }

        # ==========================================
        # MEMORY STORAGE
        # ==========================================

        memory_result = extract_memory(question)
        print("MEMORY RESULT:", memory_result)

        if memory_result["action"] == "STORE":

            store_memory(memory_result, user_id=request.user_id)

            return {

                "answer": f"✅ I'll remember that.\n\n{memory_result['memory']}",

                "sources": []

            }

        # ==========================================
        # PAPER SUGGESTION
        # ==========================================
        # Detects requests like "suggest papers about X" / "which
        # papers cover X" / "find papers on X" and returns a ranked
        # shortlist across ALL uploaded papers, instead of answering
        # from a single selected paper.
        #
        # Deliberately uses SPECIFIC WHOLE PHRASES only, not bare
        # words like "paper" or "research" -- two earlier bugs in
        # this project (is_summary triggering on "explain", and the
        # memory-question check triggering on "research") were both
        # caused by exactly this kind of overly broad single-word
        # matching, so this feature was built to avoid repeating it.

        suggestion_phrases = [
            "suggest papers",
            "suggest a paper",
            "suggest paper",
            "recommend papers",
            "recommend a paper",
            "recommend paper",
            "which papers",
            "which paper",
            "find papers about",
            "find papers on",
            "papers about",
            "papers on",
            "any papers about",
            "any papers on",
        ]

        matched_phrase = next(
            (p for p in suggestion_phrases if p in question.lower()),
            None
        )

        if matched_phrase:

            idx = question.lower().find(matched_phrase)
            topic = question[idx + len(matched_phrase):].strip(" ?.!:-")

            if not topic:
                topic = question.strip(" ?.!")

            suggestions = suggest_papers(topic)

            if not suggestions:

                answer = (
                    f"I couldn't find any uploaded papers relevant to "
                    f"'{topic}'."
                )
                sources = []

            else:

                lines = [
                    f"Papers in your uploaded collection related to "
                    f"'{topic}':\n"
                ]

                for s in suggestions:

                    lines.append(
                        f"- **{s['paper']}** (relevance: {s['similarity']})"
                        f"\n  \"{s['snippet']}...\""
                    )

                answer = "\n\n".join(lines)
                sources = [s["paper"] for s in suggestions]

            return {

                "answer": answer,

                "sources": sources

            }

        # ==========================================
        # MULTI-PAPER COMPARISON
        # ==========================================

        if request.compare_papers and len(request.compare_papers) >= 2:

            paper_contexts = retrieve_multiple_documents(

                request.compare_papers

            )

            prompt = build_comparison_prompt(

                question,

                paper_contexts

            )

            response = ollama.chat(

                model="llama3.2:1b",

                messages=[

                    {

                        "role": "system",

                        "content": "You are an AI Research Assistant."

                    },

                    {

                        "role": "user",

                        "content": prompt

                    }

                ],

                options={

                    "temperature": 0,

                    "num_predict": 700

                }

            )

            return {

                "answer": response["message"]["content"],

                "sources": request.compare_papers

            }

        
        # ==========================================
        # MEMORY RETRIEVAL
        # ==========================================

        memories = []

        memory_context = ""

        if request.use_memory:

            memories = retrieve_memory(question, user_id=request.user_id)

            for memory in memories:

                if isinstance(memory, dict):

                    memory_context += f"- {memory['memory']}\n"

                else:

                    memory_context += f"- {memory}\n"

        print("\n========== MEMORY ==========")
        print(memory_context)
        print(f"Response Time: {time.time() - start:.2f} seconds")

        # ==========================================
        # MEMORY QUESTIONS
        # ==========================================

        memory_keywords = [

            "memory",
            "remember",
            "remembered",
            "recall",
            "forget",
            "forgot",

            "my name",
            "who am i",

            "supervisor",
            "dissertation",
            "project",
            "research",
            "thesis",
            "topic",
            "goal",

            "friend",
            "friends",
            "boyfriend",
            "girlfriend",
            "wife",
            "husband",
            "partner",

            "family",
            "mother",
            "father",
            "brother",
            "sister",

            "favourite",
            "favorite",
            "colour",
            "color",
            "food",
            "drink",
            "movie",
            "music",
            "book",
            "sport",
            "team",
            "pet",

            "what do you know",
            "what do you remember"

        ]

        if (

            request.use_memory

            and any(

                keyword in question.lower()

                for keyword in memory_keywords

            )

        ):

            response = ollama.chat(

                model="llama3.2:1b",

                messages=[

                    {

                        "role": "system",

                        "content": f"""
You are an AI assistant with persistent long-term memory.

Use ONLY the memories below.

If the answer cannot be found, reply:

I don't know.

User Memory:

{memory_context}
"""

                    },

                    {

                        "role": "user",

                        "content": question

                    }

                ]

            )

            answer = response["message"]["content"]

            save_recall(

                question=question,

                expected=memory_context,

                retrieved=answer

            )

            return {

                "answer": answer,

                "sources": []

            }

                # ==========================================
        # SUMMARY DETECTION
        # ==========================================

        # FIX: the old list included bare words like "explain" and
        # "describe", which matched almost any question (e.g. "explain
        # the methodology in section 3" or "can you describe figure 2"
        # both wrongly triggered full Summary Mode). Summary Mode should
        # only fire for requests to explain/summarise the WHOLE paper,
        # not a specific aspect of it. Switched to whole-phrase matches
        # only, so a specific question falls through to the normal QA
        # path instead, where the prompt now adapts its own structure
        # to the question (see prompt_builder.py).

        summary_phrases = [

            "summary",
            "summarize",
            "summarise",
            "overview",
            "summarise this paper",
            "summarize this paper",
            "summarise this pdf",
            "summarize this pdf",
            "summarise it",
            "summarize it",
            "explain this paper",
            "explain this pdf",
            "explain the paper",
            "explain the pdf",
            "explain the selected paper",
            "what is this paper about",
            "what is this pdf about",
            "give me an overview",
            "could you explain this paper",
            "could you explain this pdf",
            "can you explain this paper",
            "can you explain this pdf",
            "tell me about this paper",
            "tell me about this pdf"

        ]

        is_summary = any(

            phrase in question.lower()

            for phrase in summary_phrases

        )

        # ==========================================
        # RAG RETRIEVAL
        # ==========================================

        documents, metadatas = retrieve_documents(

            question=question,

            paper=request.paper,

            is_summary=is_summary

        )

        print("\n========== RAG RESULTS ==========")
        print(f"Selected Paper : {request.paper if request.paper else 'All Papers'}")
        print(f"Retrieved Chunks: {len(documents)}")

        if not documents:

            return {

                "answer": "I could not find any relevant information in the selected paper.",

                "sources": []

            }

        paper_context = "\n\n".join(documents)

        # ==========================================
        # BUILD PROMPT
        # ==========================================

        prompt = build_prompt(

    question=question,

    user_memory=memory_context,

    paper_context=paper_context,

    is_summary=is_summary

)

        print("\n========== PROMPT ==========")
        print("Prompt built successfully.")

        # ==========================================
        # LLM
        # ==========================================

        response = ollama.chat(

            model="llama3.2:1b",

            messages=[

                {

                    "role": "system",

                    "content": "You are an AI Research Assistant."

                },

                {

                    "role": "user",

                    "content": prompt

                }

            ],

            options={

                "temperature": 0,

                # Raised from 400 -- answers on substantial topics were
                # being cut off mid-sentence. 900 matches the limit
                # already used for paper comparisons elsewhere in this
                # file, for consistency.
                "num_predict": 900

            }

        )

        answer = response["message"]["content"]

                # ==========================================
        # EVALUATION
        # ==========================================

        if request.use_memory:

            save_recall(

                question=question,

                expected=memory_context,

                retrieved=answer

            )

        return {

            "answer": answer,

            "sources": metadatas

        }

    except Exception as e:

        traceback.print_exc()

        return {

            "answer": f"Backend Error: {str(e)}",

            "sources": []

        }

# ==========================================
# COMPARE PAPERS
# ==========================================

@app.post("/compare")
def compare(request: CompareRequest):

    try:

        print("=" * 70)
        print("COMPARE REQUEST")
        print(request.papers)

        if len(request.papers) < 2:

            return {

                "answer": "Please select at least two papers.",

                "sources": []

            }

        # Retrieve the selected papers
        paper_contexts = retrieve_multiple_documents(
            request.papers
        )

        # Build comparison prompt
        prompt = build_comparison_prompt(

            request.question,

            paper_contexts

        )

        # Ask the LLM
        response = ollama.chat(

            model="llama3.2:1b",

            messages=[

                {

                    "role": "system",

                    "content": "You are an expert AI Research Assistant."

                },

                {

                    "role": "user",

                    "content": prompt

                }

            ],

            options={

                "temperature": 0,

                "num_predict": 900

            }

        )

        return {

            "answer": response["message"]["content"],

            "sources": request.papers

        }

    except Exception as e:

        traceback.print_exc()

        return {

            "answer": f"Comparison Error: {str(e)}",

            "sources": []

        }
# ==========================================
# PDF UPLOAD
# ==========================================

@app.post("/upload-pdf")
async def upload_pdf(file: UploadFile = File(...)):

    try:

        print("=" * 60)
        print("UPLOAD REQUEST")
        print("Filename:", file.filename)

        save_path = os.path.join(
            UPLOAD_FOLDER,
            file.filename
        )

        print("Saving to:", save_path)

        with open(save_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        print("File saved successfully.")

        chunks = ingest_pdf(save_path)

        print("Chunks indexed:", chunks)

        return {
            "status": "success",
            "filename": file.filename,
            "chunks": chunks
        }

    except Exception as e:

        traceback.print_exc()

        return {
            "status": "error",
            "message": str(e)
        }
# ==========================================
# LIST PAPERS
# ==========================================

@app.get("/papers")
def get_papers():

    papers = []

    for file in os.listdir(UPLOAD_FOLDER):

        if file.lower().endswith(".pdf"):

            papers.append(file)

    papers.sort()

    return papers


# ==========================================
# URL INGESTION
# ==========================================

@app.post("/add-url")
def add_url(request: URLRequest):

    try:

        result = ingest_url(request.url)

        if result["type"] == "pdf":

            return {

                "status": "success",

                "type": "pdf",

                "filename": result["filename"],

                "chunks": result["chunks"],

                "message": "PDF downloaded and indexed successfully."

            }

        return {

            "status": "error",

            "message": result["message"]

        }

    except Exception as e:

        traceback.print_exc()

        return {

            "status": "error",

            "message": str(e)

        }


# ==========================================
# MEMORY
# ==========================================

@app.get("/memory")
def get_memory(user_id: str = None):

    try:

        results = get_all_memories(user_id=user_id)

        return {

            "status": "success",

            "ids": results.get("ids", []),

            "memories": results.get("documents", []),

            "metadata": results.get("metadatas", [])

        }

    except Exception as e:

        traceback.print_exc()

        return {

            "status": "error",

            "message": str(e)

        }


@app.delete("/memory")
def remove_memory(memory: str, user_id: str = None):

    success = delete_memory(memory, user_id=user_id)

    if success:

        return {

            "status": "success",

            "message": "Memory deleted."

        }

    return {

        "status": "error",

        "message": "Memory not found."

    }


# ==========================================
# EVALUATION
# ==========================================

@app.get("/evaluation")
def evaluation():

    return {

        "memory_recall_accuracy": accuracy()

    }


# ==========================================
# HEALTH
# ==========================================

@app.get("/health")
def health():

    return {

        "backend": "running",

        "llm": "llama3.2",

        "papers_collection": "research_papers",

        "memory_collection": "user_memory"

    }


# ==========================================
# CONVERSATIONS
# ==========================================

@app.post("/conversation")
def save_chat(request: ConversationRequest):

    chat_id = save_conversation(

        request.messages,

        request.conversation_id

    )

    return {

        "status": "success",

        "id": chat_id

    }


@app.get("/conversations")
def list_chats():

    return get_conversations()


@app.get("/conversation/{conversation_id}")
def load_chat(conversation_id: str):

    return load_conversation(conversation_id)


@app.delete("/conversation/{conversation_id}")
def delete_chat(conversation_id: str):

    delete_conversation(conversation_id)

    return {

        "status": "success"

    }