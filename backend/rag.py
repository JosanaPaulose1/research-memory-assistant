import os
import chromadb

# ==========================================
# CHROMADB
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

client = chromadb.PersistentClient(
    path=os.path.join(BASE_DIR, "..", "chroma_db")
)

paper_collection = client.get_or_create_collection(
    name="research_papers"
)

# ==========================================
# RETRIEVE DOCUMENTS
# ==========================================

def retrieve_documents(
    question,
    paper="",
    is_summary=False
):

    try:

        # ==========================================
        # SEARCH WITHIN A SELECTED PAPER
        # ==========================================

        if paper:

            # --------------------------------------
            # SUMMARY MODE
            # --------------------------------------

            if is_summary:

                results = paper_collection.get(

                    where={
                        "paper": paper
                    }

                )

                documents = results.get("documents", [])

                metadatas = results.get("metadatas", [])

                if not documents:

                    return [], []

                pairs = list(zip(documents, metadatas))

                pairs.sort(
                    key=lambda x: x[1].get(
                        "chunk_number",
                        0
                    )
                )

                max_chunks = min(15, len(pairs))

                documents = [

                    pair[0]

                    for pair in pairs[:max_chunks]

                ]

                metadatas = [

                    pair[1]

                    for pair in pairs[:max_chunks]

                ]

            # --------------------------------------
            # QUESTION ANSWERING
            # --------------------------------------

            else:

                results = paper_collection.query(

                    query_texts=[question],

                    n_results=5,

                    where={
                        "paper": paper
                    }

                )

                documents = results.get(
                    "documents",
                    [[]]
                )[0]

                metadatas = results.get(
                    "metadatas",
                    [[]]
                )[0]

        # ==========================================
        # SEARCH ALL PAPERS
        # ==========================================

        else:

            results = paper_collection.query(

                query_texts=[question],

                n_results=8

            )

            documents = results.get(
                "documents",
                [[]]
            )[0]

            metadatas = results.get(
                "metadatas",
                [[]]
            )[0]

        # ==========================================
        # DEBUG
        # ==========================================

        print("\n========== RAG RETRIEVAL ==========")
        print(f"Selected Paper : {paper if paper else 'All Papers'}")
        print(f"Summary Mode   : {is_summary}")
        print(f"Chunks Retrieved: {len(documents)}")
        print("===================================\n")

        return documents, metadatas

    except Exception as e:

        print(f"RAG Error: {e}")

        return [], []
    # ==========================================
# RETRIEVE MULTIPLE PAPERS
# ==========================================

def retrieve_multiple_documents(papers, chunks_per_paper=5):

    retrieved_context = {}

    for paper in papers:

        results = paper_collection.query(

            query_texts=["research paper"],

            n_results=chunks_per_paper,

            where={
                "paper": paper
            }

        )

        documents = results.get(
            "documents",
            [[]]
        )[0]

        retrieved_context[paper] = documents

    print("\n" + "=" * 60)
    print("MULTI-PAPER RETRIEVAL")
    print("=" * 60)

    for paper, docs in retrieved_context.items():

        print(f"{paper}: {len(docs)} chunks")

    return retrieved_context


# ==========================================
# SUGGEST PAPERS FOR A TOPIC
# ==========================================
# Given a topic (not a specific question), searches across ALL
# uploaded papers, groups matching chunks by their source paper, and
# returns a ranked shortlist -- one entry per paper, using that
# paper's single best-matching chunk as the relevance snippet.

def suggest_papers(topic, top_n=5, results_per_query=30):

    try:

        results = paper_collection.query(
            query_texts=[topic],
            n_results=results_per_query
        )

        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        if not documents:
            return []

        best_per_paper = {}

        for doc, meta, distance in zip(documents, metadatas, distances):

            paper = meta.get("paper", "Unknown")
            similarity = round(max(0, 1 - distance), 3)

            if (
                paper not in best_per_paper
                or similarity > best_per_paper[paper]["similarity"]
            ):
                best_per_paper[paper] = {
                    "similarity": similarity,
                    "snippet": doc.strip()[:200]
                }

        ranked = sorted(
            best_per_paper.items(),
            key=lambda item: item[1]["similarity"],
            reverse=True
        )

        return [
            {
                "paper": paper,
                "similarity": info["similarity"],
                "snippet": info["snippet"]
            }
            for paper, info in ranked[:top_n]
        ]

    except Exception as e:

        print(f"Paper Suggestion Error: {e}")
        return []


# ==========================================
# BUILD COMPARISON PROMPT
# ==========================================

def build_comparison_prompt(question, paper_contexts):

    context = ""

    for paper, chunks in paper_contexts.items():

        context += f"""

==================================================
PAPER: {paper}
==================================================

"""

        context += "\n\n".join(chunks)

        context += "\n\n"

    return f"""
You are an AI Research Assistant.

You have been given multiple research papers.

Your task is to compare ONLY the uploaded papers.

Use ONLY the information provided below.

Do NOT invent information.

Do NOT use outside knowledge.

If some information is missing from the retrieved context, explicitly state that.

==============================
RESEARCH PAPERS
==============================

{context}

==============================
QUESTION
==============================

{question}

Write the comparison in Markdown.

Use the following structure:

# Research Paper Comparison

| Feature | Paper | Comparison |
|---------|-------|------------|

Then include:

## Similarities

- ...

## Differences

- ...

## Strengths

- ...

## Limitations

- ...

## Conclusion

Summarize which paper is more suitable for different use cases based ONLY on the uploaded papers.
"""