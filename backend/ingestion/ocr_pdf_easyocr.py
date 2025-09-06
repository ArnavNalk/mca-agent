# backend/ingestion/ocr_pdf_easyocr.py
from __future__ import annotations
import argparse, json, re
from pathlib import Path
import fitz  # PyMuPDF
import easyocr

CHAPTER_RE = re.compile(r"^CHAPTER\s+([IVXLC]+)\b", re.IGNORECASE)
SECTION_RE = re.compile(r"^(\d+(?:\.\d+)+)(?:\s*[–-]\s*|\s+)?(.*)$")

def clean(s: str) -> str:
    return (s.replace("\u00a0"," ")
             .replace("Â","")
             .replace("ﬁ","fi").replace("ﬂ","fl")
             .replace("“",'"').replace("”",'"')
             .replace("’","'").replace("–","-").replace("—","-")
             )

def guess_type(text: str) -> str:
    t = text.strip()
    if CHAPTER_RE.match(t): return "chapter"
    if SECTION_RE.match(t): return "section"
    return "paragraph"

def ocr_pdf(pdf_path: Path, doc_id: str, year: int, lang="en"):
    reader = easyocr.Reader([lang], gpu=False)
    doc = fitz.open(pdf_path)
    records = []
    for pno in range(len(doc)):
        page = doc[pno]
        # Render page to image
        pix = page.get_pixmap(dpi=200)  # 200 dpi is a good speed/quality tradeoff
        img = pix.tobytes("png")

        # OCR
        lines = reader.readtext(img, detail=0, paragraph=True)
        if not lines:
            continue

        # Combine OCR lines into paragraphs (split on blank-like separations)
        joined = "\n".join([clean(l) for l in lines if l and l.strip()])
        # Simple paragraph split by double newlines / long gaps
        paras = [para.strip() for para in re.split(r"\n\s*\n", joined) if para.strip()]

        for para in paras:
            rec_type = guess_type(para)
            records.append({
                "doc_id": doc_id,
                "year": year,
                "page": pno + 1,
                "type": rec_type,
                "text": para
            })
        print(f"OCR page {pno+1}/{len(doc)} -> {len(paras)} blocks")

    return records

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--doc-id", required=True)
    ap.add_argument("--year", type=int, required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    recs = ocr_pdf(Path(args.pdf), args.doc_id, args.year)
    with out_path.open("w", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"Wrote {len(recs)} records -> {out_path}")

if __name__ == "__main__":
    main()
