from app.services.data_ingestion import DocumentParser, StructureAwareChunker
from app.config import CHUNK_SIZE, CHUNK_OVERLAP

# Check PER 26 sanksi
text = DocumentParser.parse_pdf("uploads/PER 26 2024, BIAYA PENYELENGGARAAN PENDIDIKAN ITB-SIGNED_STAMPED-OCR (3).pdf")
chunker = StructureAwareChunker(chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP)
chunks = chunker.chunk_text(text=text, metadata={"source": "PER 26...", "file_type": ".pdf"})
print(f"PER 26 chunks: {len(chunks)}")
for i, chunk in enumerate(chunks):
    t = chunk["text"]
    meta = chunk["metadata"]
    if "Ayat (10)" in t and "sanksi" in t.lower():
        print(f"  chunk {i}: bab={meta.get('bab')!r} pasal={meta.get('pasal')!r} ayat={meta.get('ayat')!r}")
        print(f"  {t[:200]}\n")

# Check Kalender
text2 = DocumentParser.parse_pdf("uploads/Kalender_Pendidikan_2025_2026_No_496 (2).pdf")
chunks2 = chunker.chunk_text(text=text2, metadata={"source": "Kalender...", "file_type": ".pdf"})
print(f"\nKalender chunks: {len(chunks2)}")
for i, chunk in enumerate(chunks2):
    t = chunk["text"]
    meta = chunk["metadata"]
    if "Rencana Studi" in t and "Februari 2026" in t:
        print(f"  chunk {i}: bab={meta.get('bab')!r} page={meta.get('page')!r}")
    if "Yudisium" in t and "Juli 2026" in t and meta.get('bab') == 'Bagian 3.3':
        print(f"  chunk {i}: bab={meta.get('bab')!r} (Yudisium 3.3 ok)")
