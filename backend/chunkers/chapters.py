from pathlib import Path
import json

INTERIM_DIR = Path("data/interim")
PROC_DIR = Path("data/processed")
PROC_DIR.mkdir(parents=True, exist_ok=True)

def chunk(records):
    out = []
    buf = []
    cur_chap, cur_sec = None, None
    for r in records:
        if r["type"] == "chapter":
            cur_chap = r["text"]
        elif r["type"] == "section":
            cur_sec = r["text"].split(" ",1)[0]
        buf.append(r["text"])
        if len(" ".join(buf)) > 800:
            out.append({
                "text": " ".join(buf),
                "metadata": {"chapter": cur_chap, "section": cur_sec, "year": r["year"], "doc_id": r["doc_id"]}
            })
            buf=[]
    if buf:
        out.append({
            "text": " ".join(buf),
            "metadata": {"chapter": cur_chap, "section": cur_sec, "year": records[0]["year"], "doc_id": records[0]["doc_id"]}
        })
    return out

def main():
    for f in INTERIM_DIR.glob("*_parsed.jsonl"):
        chunks=[]
        with f.open(encoding="utf-8") as fh:
            recs=[json.loads(line) for line in fh]
        chunks=chunk(recs)
        out_file=PROC_DIR/f.name.replace("_parsed","_chunks")
        with out_file.open("w",encoding="utf-8") as fo:
            for c in chunks:
                fo.write(json.dumps(c,ensure_ascii=False)+"\n")
        print(f"Built {len(chunks)} chunks -> {out_file}")

if __name__=="__main__":
    main()
