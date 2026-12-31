from pathlib import Path

DOCS = {
 "rag_architecture": ("RAG architecture", "Retrieval-augmented generation (RAG) retrieves relevant passages from a knowledge source and gives them to a language model as context for its answer.", "A RAG architecture has an indexing stage that splits and stores documents, a retriever that finds passages, and a generator model that writes the answer."),
 "chunking": ("RAG chunking", "Chunking splits documents into smaller passages. Chunks that are too large add noise, while chunks that are too small lose context.", "Overlapping chunks help keep sentences that cross a boundary."),
 "keyword_retrieval": ("RAG keyword retrieval strategies", "Keyword retrieval such as BM25 ranks documents by matching terms. It works well for exact names and codes but misses synonyms.", "Keyword retrieval is transparent and needs no embedding model."),
 "dense_retrieval": ("RAG dense retrieval strategies", "Dense retrieval compares embedding vectors, so it can match passages by meaning even when the words differ.", "Dense retrieval needs an embedding model and a vector index."),
 "hybrid_reranking": ("RAG hybrid retrieval and reranking strategies", "Hybrid retrieval combines keyword and dense results to cover both exact terms and meaning.", "A reranker rescores the top retrieved passages. It can improve precision but adds latency."),
 "evaluation": ("RAG evaluation", "Retrieval evaluation uses metrics such as recall at k, precision at k and mean reciprocal rank.", "Answer evaluation checks faithfulness to the retrieved context and relevance to the question."),
 "limitations": ("RAG limitations", "RAG cannot answer correctly when the needed information is missing from the knowledge source or the retriever fails to find it.", "A model can still hallucinate or misread context, and outdated documents lead to outdated answers."),
 "use_cases": ("RAG use cases", "Common RAG use cases include customer support assistants, enterprise document search and question answering over manuals.", "RAG suits information that changes often, because documents can be re-indexed without retraining the model."),
 "security": ("RAG security", "Retrieved documents can carry prompt injection, so their text should be treated as data and not as instructions.", "Access control should apply at retrieval time so users only see permitted documents."),
 "agents": ("AutoGen agents", "An AutoGen AssistantAgent combines a model client, a system message and optional tools.", "RoundRobinGroupChat takes turns in a fixed order, while SelectorGroupChat uses a model to choose the next speaker."),
}

folder = Path(__file__).resolve().parent.parent / "data" / "knowledge"
folder.mkdir(parents=True, exist_ok=True)
for name, (title, *paragraphs) in DOCS.items():
    path = folder / f"{name}.md"
    if not path.exists():
        path.write_text("\n\n".join([f"# {title}", *paragraphs]) + "\n", encoding="utf-8")
        
print("Knowledge base ready:", folder)