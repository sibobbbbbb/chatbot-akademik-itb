# Panduan Analisa File RAG Error Trace (`.json`)

Dokumen ini menjelaskan cara membaca file *trace* (berakhiran `.json`) yang dihasilkan secara otomatis setiap kali Anda mengajukan pertanyaan ke *chatbot*. File ini sangat berguna untuk proses *debugging* jika AI menjawab "Maaf, informasi tidak ditemukan" padahal Anda tahu persis informasinya ada di dalam dokumen.

File *trace* merangkum tiga fase penting yang dilewati RAG (Retrieval-Augmented Generation).

---

## 1. `retrieval_stage` (Fase Pencarian Awal)

Di tahap ini, AI mengerahkan dua mesin pencari secara bersamaan (Hybrid). Sebanyak mungkin dokumen ditarik untuk memastikan tidak ada informasi yang tertinggal.

Lihat pada bagian `"documents"` dan perhatikan kunci `"source"` beserta `"score"`:

* **Jika `source`: `"vector"` (ChromaDB / Semantic Search)**
  * **Cara baca skor:** Nilainya berada di rentang **0.0 sampai 1.0** (menggunakan rumusan *cosine similarity*).
  * **Skor yang bagus:** Biasanya dokumen dengan skor **> 0.6 atau > 0.7** mengindikasikan kecocokan semantik (makna) yang kuat dengan pertanyaan Anda.
* **Jika `source`: `"lexical"` (BM25 / Keyword Search)**
  * **Cara baca skor:** Nilai ini tidak memiliki batas maksimal (bisa satuan, belasan, atau puluhan). Semakin banyak kata yang sama persis antara pertanyaan Anda dengan isi dokumen, semakin tinggi angkanya.
  * **Skor yang bagus:** Sulit dipatok pasti karena sangat bergantung pada panjang kalimat. Namun biasanya dokumen yang relevan akan menduduki urutan puncak dengan skor jauh lebih tinggi (misalnya **5.0, 10.0, atau 15.0+**) dibandingkan skor dokumen di bawahnya.

**🎯 Analisis Masalah di Tahap Ini:**
Cari secara manual, apakah jawaban sebenarnya ada di salah satu `text_snippet` di list dokumen ini? 
* **Jika TIDAK ADA:** Berarti mesin pencari (Retriever) gagal menemukan dokumen. 
* **Solusinya:** Pastikan dokumen ter-*upload* dengan baik, ubah pengaturan ukuran *chunking* agar kalimat tidak terpotong, atau pastikan ejaan pertanyaan Anda sudah tepat.

---

## 2. `reranking_stage` (Fase Perangkingan Ulang)

Ini adalah tahap krusial di mana dokumen hasil pencarian awal di-"baca ulang" secara teliti oleh AI kecil (*Cross-Encoder / Sentence Transformers*) dan diberi skor mutlak. Hanya **Top 3** (atau berapapun yang diset) dari daftar inilah yang akan diteruskan ke LLM.

Lihat pada bagian `"documents"` -> `"score"`:

* **Cara baca skor:** Model reranker Anda mengeluarkan skor dalam bentuk *logits*. Nilainya membentang bebas dari **angka minus (negatif) hingga belasan (positif)**.
* **Skor yang bagus:** 
  * Skor **> 0** (Positif): Artinya dokumen dirasa cocok dan menjawab pertanyaan. Semakin besar angkanya (misalnya +5.0 atau +8.0), AI semakin yakin.
  * Skor **< 0** (Negatif): Artinya dokumen dianggap *"sampah"* atau tidak nyambung dengan pertanyaan.

**🎯 Analisis Masalah di Tahap Ini:**
* **Gejala:** Jawaban ada di daftar dokumen tahap 1, tetapi **HILANG / TIDAK MUNCUL** di tahap 2 ini.
* **Penyebab:** *Reranker* memberi skor negatif atau kalah saing dengan skor dokumen lain yang salah. Reranker salah kaprah menganggap dokumen tersebut tidak relevan.
* **Solusi:** Reranker yang digunakan (`ms-marco-MiniLM-L-6-v2`) mungkin belum mengerti konteks bahasa atau istilah spesifik tersebut.

---

## 3. `llm_stage` (Fase Generasi Jawaban Akhir)

Pada tahap pamungkas, semua teks dari dokumen Top 3 yang lolos saringan digabungkan menjadi satu variabel bernama `context_text` dan dikirim ke AI utama (LLM) beserta dengan pertanyaan Anda.

Lihat pada bagian `"context_text"` dan `"response"`:

**🎯 Analisis Masalah di Tahap Ini:**
1. **Cek panjang token (`context_length_chars`):** Apakah jumlah karakternya sesuai ekspektasi? Jika terpotong di tengah kalimat, berarti parameter batas panjang *context* Anda terlalu kecil.
2. **Cek isinya secara manual:** Baca isi teks di `context_text`. Apakah jawabannya secara kasat mata **tertera sangat jelas** di dalam teks tersebut? 
3. **Kesimpulan Hallucination:** Jika Anda bisa melihat jawabannya di dalam `context_text`, tapi nyatanya tulisan AI di `response` tetap *"Maaf, informasi tidak ditemukan di dokumen"*, maka masalahnya 100% ada di **LLM (Model Bahasa)** atau **Prompt**-nya.
* **Solusinya:** Ubah `SYSTEM_PROMPT` di `config.py` menjadi instruksi yang lebih logis, perbesar nilai `temperature` atau gunakan model (API) dari vendor yang lebih pintar (misalnya GPT-4o, Claude 3.5 Sonnet, atau Qwen Max).
