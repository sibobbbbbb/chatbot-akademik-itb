from app.services.data_ingestion import DocumentParser, StructureAwareChunker
from app.config import CHUNK_SIZE, CHUNK_OVERLAP

text = DocumentParser.parse_pdf("uploads/Kalender_Pendidikan_2025_2026_No_496 (2).pdf")
chunker = StructureAwareChunker(chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP)
chunks = chunker.chunk_text(text=text, metadata={"source": "Kalender_Pendidikan_2025_2026_No_496 (2).pdf", "file_type": ".pdf"})

print(f"Total chunks: {len(chunks)}\n")

# Show first 10 chunks to understand document structure
for i, chunk in enumerate(chunks[:12]):
    t = chunk["text"]
    meta = chunk["metadata"]
    print(f"=== chunk {i} bab={meta.get('bab')!r} page={meta.get('page')!r} ===")
    print(t[:600])
    print()
