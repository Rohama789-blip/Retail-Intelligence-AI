"""Chunk policy files, index in ChromaDB, retrieve with sources."""
import hashlib, re
from functools import lru_cache
from core import ROOT

def chunks(size=400, overlap=80):
    for f in sorted((ROOT / "knowledge_base").glob("*.txt")):
        text = f.read_text().strip()
        for i, start in enumerate(range(0, max(len(text) - overlap, 1), size - overlap)):
            part = text[start:start + size]
            yield {"id": hashlib.sha1(f"{f.name}{i}{part}".encode()).hexdigest(), "source": f.name, "chunk": i, "text": part}

@lru_cache
def collection():
    import chromadb
    from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
    ef = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
    col = chromadb.PersistentClient(path=str(ROOT / "vector_db")).get_or_create_collection("policies", embedding_function=ef, metadata={"hnsw:space": "cosine"})
    refresh(col)
    return col

def refresh(col=None):
    col = col or collection()
    new = {c["id"]: c for c in chunks()}; old = set(col.get()["ids"])
    if old - set(new): col.delete(ids=list(old - set(new)))
    add = [c for i, c in new.items() if i not in old]
    if add: col.add(ids=[c["id"] for c in add], documents=[c["text"] for c in add], metadatas=[{"source": c["source"], "chunk": c["chunk"]} for c in add])
    return len(new)

def search(query, k=4, source=None):
    """Returns (hits, mode). Falls back to word overlap if the vector stack is unavailable."""
    try:
        res = collection().query(query_texts=[query], n_results=k, where={"source": source} if source else None)
        hits = [{"text": t, **m, "score": round(1 - d, 3)} for t, m, d in zip(res["documents"][0], res["metadatas"][0], res["distances"][0])]
        return [h for h in hits if h["score"] > 0.15], "semantic"
    except Exception as e:
        words = lambda s: {w[:5] for w in re.findall(r"[a-z]{4,}", s.lower())} - {"what", "compa", "polic", "custo", "produ", "after"}
        q = words(query)
        scored = [{**c, "score": len(q & words(c["text"] + " " + c["source"].replace("_", " ")))} for c in chunks() if not source or c["source"] == source]
        return sorted([c for c in scored if c["score"]], key=lambda c: -c["score"])[:k], f"keyword fallback ({type(e).__name__})"
