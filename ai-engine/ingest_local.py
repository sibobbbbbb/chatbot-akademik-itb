import os
import shutil
from pathlib import Path
from app.services.data_ingestion import DocumentParser, StructureAwareChunker, DataIndexer
from app.config import CHUNK_SIZE, CHUNK_OVERLAP, CHROMA_PERSIST_DIR, CHROMA_COLLECTION_NAME, BM25_INDEX_PATH, BM25_METADATA_PATH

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

    # --- Hapus semua data lama sebelum re-index ---

    # 1. Kosongkan isi folder chroma_db (bukan foldernya sendiri)
    # Di docker-compose folder ini adalah bind mount, dan menghapus titik mount
    # selalu gagal dengan "Device or resource busy" — jadi hapus isinya saja.
    chroma_path = Path(CHROMA_PERSIST_DIR)
    chroma_path.mkdir(parents=True, exist_ok=True)
    for item in chroma_path.iterdir():
        if item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink()
    print("Isi folder chroma_db dikosongkan.")

    # 2. Hapus file BM25 index
    for pkl_path in [BM25_INDEX_PATH, BM25_METADATA_PATH]:
        if Path(pkl_path).exists():
            Path(pkl_path).unlink()
            print(f"File BM25 '{Path(pkl_path).name}' dihapus.")

    print("Semua data lama telah dihapus. Memulai indexing bersih...\n")

    indexer = DataIndexer()
    indexer._init_chromadb()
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
