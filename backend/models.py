from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

# ==========================================
# CHAT
# ==========================================

from typing import Optional, List

class ChatRequest(BaseModel):

    message: str

    paper: Optional[str] = None

    compare_papers: Optional[List[str]] = None

    use_memory: bool = True

    # Added: identifies which user's memory to read/write. Generated
    # once per browser in the frontend (localStorage) and sent with
    # every request. Optional so existing calls without it don't
    # break -- main.py falls back to a shared "default_user" bucket
    # if this is missing, matching the old (unscoped) behaviour.
    user_id: Optional[str] = None

# ==========================================
# COMPARE PAPERS
# ==========================================

class CompareRequest(BaseModel):

    papers: List[str]

    question: str

class ChatResponse(BaseModel):
    answer: str
    sources: List[Dict[str, Any]] = Field(default_factory=list)


# ==========================================
# URL
# ==========================================

class URLRequest(BaseModel):
    url: str


# ==========================================
# MEMORY
# ==========================================

class MemoryRequest(BaseModel):
    memory: str


class MemoryResponse(BaseModel):
    status: str
    memories: List[str] = Field(default_factory=list)
    metadata: List[Dict[str, Any]] = Field(default_factory=list)


# ==========================================
# CONVERSATION
# ==========================================

class ConversationRequest(BaseModel):
    messages: List[Dict[str, Any]]
    conversation_id: Optional[str] = None


class ConversationResponse(BaseModel):
    status: str
    id: str


# ==========================================
# PAPER
# ==========================================

class PaperResponse(BaseModel):
    status: str
    filename: str
    chunks: int


# ==========================================
# HEALTH
# ==========================================

class HealthResponse(BaseModel):
    backend: str
    llm: str
    papers_collection: str
    memory_collection: str


# ==========================================
# EVALUATION
# ==========================================

class EvaluationResponse(BaseModel):
    memory_recall_accuracy: float