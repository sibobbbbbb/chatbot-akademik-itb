# Chatbot Akademik ITB

Chatbot Akademik ITB adalah sistem RAG (Retrieval-Augmented Generation) berbasis *Local LLM* yang dirancang untuk menjawab pertanyaan terkait dokumen akademik resmi Institut Teknologi Bandung (ITB) seperti Buku Peraturan Akademik, Panduan Penyelenggaraan Program Magister (P3M), dan Panduan Doktor.

## Arsitektur RAG

Sistem ini menggunakan arsitektur RAG modular tingkat lanjut:
1. **Hybrid Retrieval (Vector + Lexical):** Menggabungkan Semantic Search berbasis ChromaDB dengan *Dense Embeddings* (`paraphrase-multilingual-MiniLM-L12-v2`) dan Keyword Search (Lexical) menggunakan BM25. Hasil digabungkan menggunakan metode *Reciprocal Rank Fusion* (RRF).
2. **Cross-Encoder Re-Ranking:** Hasil hibrida kemudian diurutkan ulang menggunakan model Cross-Encoder (`mmarco-mMiniLMv2-L12-H384-v1`) untuk menjamin akurasi dan konteks tingkat tinggi khusus pada teks bahasa Indonesia.
3. **LLM Generation:** LLM kemudian menghasilkan jawaban terstruktur berdasarkan konteks yang relevan.

## Fitur Utama

- **Structure-Aware Chunking:** Dokumen PDF dipotong-potong (chunking) dengan mempertahankan hierarki struktural (Bab, Pasal, Ayat). Jika sebuah potongan tidak memiliki *header*, sistem secara otomatis akan menarik status hierarki dari potongan sebelumnya. Ini memastikan LLM selalu mengetahui konteks struktur hukum dari potongan dokumen yang dibacanya.
- **Logical Page Extraction:** Sistem tidak menggunakan perhitungan halaman fisik PDF, melainkan memindai *footer/header* PDF untuk mencari **nomor halaman cetak** aslinya, sehingga menghasilkan sitasi referensi yang ramah manusia.
- **Deduplikasi Referensi Otomatis:** Meskipun sebuah Bab/Pasal terpecah menjadi beberapa chunk, API secara otomatis akan memfilter duplikasi struktur sehingga Frontend mendapatkan referensi yang bersih.
- **Ukuran Potongan Efisien:** Menggunakan `CHUNK_SIZE` sebesar 250 token untuk memastikan kecocokan dengan batas 384-token pada Cross-Encoder Re-ranker.

## Cara Menjalankan (Docker Compose)

1. Lakukan Ingestion Data:
   ```bash
   cd ai-engine
   python ingest_local.py
   cd ..
   ```

2. Jalankan Container:
   ```bash
   docker-compose up -d --build
   ```

Sistem AI Engine akan tersedia di `http://localhost:8001`.