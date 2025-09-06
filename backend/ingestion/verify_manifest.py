import json
from pathlib import Path

MANIFEST = Path("data/manifest.json")

def main():
    if not MANIFEST.exists():
        raise FileNotFoundError("data/manifest.json not found")
    docs = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for d in docs:
        path = Path(d["path"])
        if not path.exists():
            print(f"MISS: {d['doc_id']} -> {path}")
        else:
            size_mb = path.stat().st_size / (1024*1024)
            print(f"OK  : {d['doc_id']} ({d['year']}) at {path} [{size_mb:.2f} MB]")

if __name__ == "__main__":
    main()
