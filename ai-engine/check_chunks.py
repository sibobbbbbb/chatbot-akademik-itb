from app.services.data_ingestion import DocumentParser, StructureAwareChunker
from app.config import CHUNK_SIZE, CHUNK_OVERLAP

# --- Check P3M: V.4 Predikat Kelulusan (cumlaude IPK) ---
p3m_file = "uploads/Panduan Penyelenggaraan Program Magister (P3M) Versi 7.1 2025-1.pdf"
text = DocumentParser.parse_pdf(p3m_file)
chunker = StructureAwareChunker(chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP)
chunks = chunker.chunk_text(
    text=text,
    metadata={"source": "Panduan Penyelenggaraan Program Magister (P3M) Versi 7.1 2025-1.pdf", "file_type": ".pdf"}
)
print(f"P3M chunks: {len(chunks)}")
for i, chunk in enumerate(chunks):
    t = chunk["text"]
    if "cumlaude" in t.lower() or "predikat" in t.lower() and "3,75" in t:
        print(f"\n  chunk {i}: bab={chunk['metadata'].get('bab')!r} page={chunk['metadata'].get('page')!r}")
        print(f"  {t[:400]}")
        print("  ---")

# --- Check Kalender 2025-2026: Bagian 2.2 and 3.3 ---
print("\n\n=== Kalender ===")
kal_file = "uploads/Kalender_Pendidikan_2025_2026_No_496 (2).pdf"
text2 = DocumentParser.parse_pdf(kal_file)
chunks2 = chunker.chunk_text(text2, metadata={"source": "Kalender_Pendidikan_2025_2026_No_496 (2).pdf", "file_type": ".pdf"})
print(f"Kalender chunks: {len(chunks2)}")
for i, chunk in enumerate(chunks2):
    t = chunk["text"]
    meta = chunk["metadata"]
    if "Rencana Studi" in t and "Februari 2026" in t:
        print(f"  chunk {i}: bab={meta.get('bab')!r} page={meta.get('page')!r}")
        print(f"  {t[:200]}")
    if "Yudisium" in t and meta.get('bab') == 'Bagian 3.3':
        print(f"  chunk {i}: bab={meta.get('bab')!r} (Yudisium 3.3 ok)")

# --- Check P3M cuti ---
print("\n\n=== P3M Cuti ===")
for i, chunk in enumerate(chunks):
    t = chunk["text"]
    if "cuti" in t.lower() and "2 (dua) semester" in t:
        print(f"  chunk {i}: bab={chunk['metadata'].get('bab')!r} page={chunk['metadata'].get('page')!r}")
        print(f"  {t[:300]}")
