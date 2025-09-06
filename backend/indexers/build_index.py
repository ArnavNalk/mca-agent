import numpy as np, pickle, json
from pathlib import Path
from sentence_transformers import SentenceTransformer
from rank_bm25 import BM25Okapi

PROC_DIR = Path("data/processed")
INDEX_DIR = Path("data/index")
INDEX_DIR.mkdir(parents=True, exist_ok=True)

def main():
    texts, corpus = [], []
    for f in PROC_DIR.glob("*_chunks.jsonl"):
        with f.open(encoding="utf-8") as fh:
            for line in fh:
                rec=json.loads(line)
                texts.append(rec)
                corpus.append(rec["text"].split())
    print("Total chunks:",len(texts))

    embedder=SentenceTransformer("all-MiniLM-L6-v2")
    emb=embedder.encode([t["text"] for t in texts],normalize_embeddings=True)

    bm25=BM25Okapi(corpus)

    np.save(INDEX_DIR/"embeddings.npy",emb)
    pickle.dump(texts,open(INDEX_DIR/"meta.pkl","wb"))
    pickle.dump(bm25,open(INDEX_DIR/"bm25.pkl","wb"))

    print("Index built.")

if __name__=="__main__":
    main()
