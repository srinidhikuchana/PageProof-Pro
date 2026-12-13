"""Lazy CPU models and a rebuildable Chroma index. SQLite owns the text."""
import hashlib
import os
from functools import lru_cache


@lru_cache(maxsize=1)
def engines():
    import chromadb
    from chromadb.config import Settings
    from sentence_transformers import SentenceTransformer, CrossEncoder
    client = chromadb.EphemeralClient(Settings(anonymized_telemetry=False))
    collection = client.get_or_create_collection("passages", metadata={"hnsw:space": "cosine"},
                                                 embedding_function=None)
    encoder = SentenceTransformer(os.getenv("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2"), device="cpu")
    ranker = CrossEncoder(os.getenv("RANK_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2"), device="cpu")
    return collection, encoder, ranker


def fuse(*rankings):
    scores = {}
    for ranking in rankings:
        for rank, key in enumerate(ranking, 1):
            scores[key] = scores.get(key, 0) + 1 / (60 + rank)
    return sorted(scores, key=scores.get, reverse=True)


def retrieve(db, question, lexical):
    rows = db.execute("SELECT rowid,file,page,body FROM notes").fetchall()
    if not rows:
        return []
    store, encoder, ranker = engines()
    docs = {}
    keys = {}
    for rowid, name, page, body in rows:
        key = hashlib.sha256(repr((rowid, name, page, body)).encode()).hexdigest()
        keys[rowid] = key
        docs[key] = dict(file=name, page=page, text=body)
    current = set(store.get(include=[])["ids"])
    obsolete = current - docs.keys()
    if obsolete:
        store.delete(ids=list(obsolete))
    missing = sorted(docs.keys() - current)
    for offset in range(0, len(missing), 32):
        batch = missing[offset:offset+32]
        vectors = encoder.encode([docs[k]["text"] for k in batch], normalize_embeddings=True)
        store.upsert(ids=batch, embeddings=vectors.tolist())
    hits = store.query(query_embeddings=encoder.encode([question], normalize_embeddings=True).tolist(),
                       n_results=min(len(docs), 15), include=["distances"])
    dense = [k for k, d in zip(hits["ids"][0], hits["distances"][0]) if d <= 0.78]
    sparse = [keys[r["row"]] for r in lexical]
    candidates = fuse(sparse, dense)[:12]
    if not candidates:
        return []
    scores = ranker.predict([(question, docs[k]["text"]) for k in candidates], batch_size=4)
    ranked = sorted(zip(candidates, scores), key=lambda pair: -float(pair[1]))
    return [dict(docs[k], id=i, score=round(float(score), 3),
                 via="Both" if k in dense and k in sparse else "Semantic" if k in dense else "BM25")
            for i, (k, score) in enumerate(ranked[:5], 1)]
