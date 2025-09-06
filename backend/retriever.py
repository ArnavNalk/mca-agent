import numpy as np, pickle
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

class HybridRetriever:
    def __init__(self, alpha=0.5, index_dir="data/index"):
        self.alpha = alpha
        self.index_dir = index_dir
        self.texts = pickle.load(open(f"{index_dir}/meta.pkl","rb"))
        self.embeddings = np.load(f"{index_dir}/embeddings.npy")
        self.ids = list(range(len(self.texts)))
        self.bm25 = pickle.load(open(f"{index_dir}/bm25.pkl","rb"))
        self.embedder = SentenceTransformer("all-MiniLM-L6-v2")

    def search(self, query: str, top_k=8, year_filter=None):
        q_emb = self.embedder.encode([query], normalize_embeddings=True)
        emb_scores = np.dot(self.embeddings, q_emb[0])
        bm25_scores = self.bm25.get_scores(query.split())
        scores = self.alpha * emb_scores + (1 - self.alpha) * bm25_scores
        ranked = sorted(zip(self.ids, scores), key=lambda x: x[1], reverse=True)
        hits = []
        for idx, score in ranked[:top_k*2]:
            meta = self.texts[idx]
            if year_filter and meta.get("year") not in year_filter:
                continue
            hits.append({"score": float(score), "text": meta["text"], "metadata": meta})
            if len(hits) >= top_k:
                break
        return hits
