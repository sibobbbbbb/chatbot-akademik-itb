import os
from pathlib import Path
from app.services.data_ingestion import DocumentParser, StructureAwareChunker, DataIndexer
from app.config import CHUNK_SIZE, CHUNK_OVERLAP

UPLOAD_DIR = Path("uploads")

def ingest_locally():
    print("Memulai Ingestion secara LOKAL (tanpa HTTP API)...")
    if not UPLOAD_DIR.exists():
        print(f"Folder {UPLOAD_DIR} tidak ditemukan!")
        return

    files_to_upload = list(UPLOAD_DIR.glob("*.pdf"))
    if not files_to_upload:
        print("Tidak ada file PDF di dalam folder uploads/.")
        return

    print(f"Ditemukan {len(files_to_upload)} dokumen.")
    indexer = DataIndexer()
    # Wipe ChromaDB collection entirely so stale chunks from prior runs are removed.
    # This prevents old chunks (with wrong metadata) from persisting when chunk
    # count changes between ingestion runs.
    try:
        import chromadb
        from app.config import CHROMA_PERSIST_DIR, CHROMA_COLLECTION_NAME
        client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
        client.delete_collection(CHROMA_COLLECTION_NAME)
        print(f"ChromaDB collection '{CHROMA_COLLECTION_NAME}' dihapus untuk re-index bersih.")
    except Exception as e:
        print(f"Catatan: gagal menghapus koleksi ChromaDB ({e}) — lanjut dengan upsert.")
    # Reinitialize so a fresh collection is created
    indexer._init_chromadb()
    # Clear BM25 corpus so a full re-index starts from scratch (avoids duplicate entries)
    indexer.bm25_corpus = []
    indexer.bm25_metadata = []
    indexer.bm25_index = None
    
    berhasil = 0
    gagal = 0

    for file_path in files_to_upload:
        print(f"Memproses {file_path.name}...")
        try:
            text = DocumentParser.parse_pdf(str(file_path))
            chunker = StructureAwareChunker(chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP)
            chunks = chunker.chunk_text(
                text=text,
                metadata={"source": file_path.name, "file_type": ".pdf"}
            )
            indexer.index_chunks(chunks, source_file=file_path.name)
            print(f"[OK] Sukses: {file_path.name} ({len(chunks)} chunks)")
            berhasil += 1
        except Exception as e:
            print(f"[GAGAL] {file_path.name} - Error: {str(e)}")
            gagal += 1

    print("\n--- Ringkasan Ingestion ---")
    print(f"Berhasil: {berhasil}")
    print(f"Gagal: {gagal}")
    print("Selesai! Database chroma_db lokal sudah terupdate.")

if __name__ == "__main__":
    ingest_locally()
