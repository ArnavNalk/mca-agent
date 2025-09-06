from pathlib import Path
import json, re
import fitz  # PyMuPDF

RAW_DIR = Path("data/raw")
INTERIM_DIR = Path("data/interim")
INTERIM_DIR.mkdir(parents=True, exist_ok=True)

CHAPTER_RE = re.compile(r"^CHAPTER\s+([IVXLC]+)\b", re.IGNORECASE)
# Accept headings like "1.1.2 Title" or "1.1.2" alone
SECTION_RE = re.compile(r"^(\d+(?:\.\d+)+)(?:\s*[–-]\s*|\s+)?(.*)$")

def clean(s: str) -> str:
    return (s.replace("\u00a0"," ")
             .replace("Â","")
             .replace("â€“","-")
             .replace("â€”","-")
             .replace("â€œ",'"').replace("â€",'"')
             .replace("â€˜","'").replace("â€™","'")
             .replace("","•")
             )

def parse_pdf(pdf_path: Path, doc_id: str, year: int):
    doc = fitz.open(pdf_path)
    records = []

    for page_num, page in enumerate(doc, start=1):
        # blocks sorted by reading order
        blocks = sorted(page.get_text("blocks"), key=lambda b: (round(b[1],1), round(b[0],1)))
        carry = ""  # for merging wrapped lines

        def flush_para(buf: str):
            t = buf.strip()
            if not t: return
            if CHAPTER_RE.match(t):
                rec_type = "chapter"
            elif SECTION_RE.match(t):
                rec_type = "section"
            else:
                rec_type = "paragraph"
            records.append({
                "doc_id": doc_id, "year": year, "page": page_num,
                "type": rec_type, "text": t
            })

        for b in blocks:
            text = clean(b[4]).strip()
            if not text:
                continue

            # Merge obvious line wraps: if previous doesn't end with ., :, ;, ?, !, or •
            if carry:
                if not re.search(r"[.:;?!]$|•\s*$", carry):
                    carry = (carry + " " + text).strip()
                else:
                    flush_para(carry)
                    carry = text
            else:
                carry = text

        if carry:
            flush_para(carry)
            carry = ""

    return records

def main():
    manifest = json.loads(Path("data/manifest.json").read_text(encoding="utf-8"))
    for entry in manifest:
        path = Path(entry["path"])
        out_file = INTERIM_DIR / f"{entry['doc_id']}_parsed.jsonl"
        print(f"Parsing {path} -> {out_file}")
        records = parse_pdf(path, entry["doc_id"], entry["year"])
        with out_file.open("w", encoding="utf-8") as f:
            for r in records:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

if __name__ == "__main__":
    main()
