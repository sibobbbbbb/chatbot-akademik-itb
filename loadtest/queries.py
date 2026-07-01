"""Dataset query untuk load testing.

Sumber utama: ai-engine/ground_truth.csv (kolom "Pertanyaan (Kueri Uji)").
Ditambah query out-of-scope untuk menyentuh jalur domain classifier rejection.
"""
import csv
from pathlib import Path

_CSV_PATH = Path(__file__).parent.parent / "ai-engine" / "ground_truth.csv"
_QUERY_COLUMN = "Pertanyaan (Kueri Uji)"

ACADEMIC_QUERIES: list[str] = []
if _CSV_PATH.exists():
    with open(_CSV_PATH, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            q = row.get(_QUERY_COLUMN, "").strip()
            if q:
                ACADEMIC_QUERIES.append(q)

# Query di luar domain ITB — menyentuh jalur _is_academic_query → reject / fallback
# Di Konfigurasi 1 (mock LLM) classifier selalu return "ya" sehingga tetap masuk RAG.
# Di Konfigurasi 2 (LLM nyata) query ini akan direject oleh domain classifier.
OUT_OF_SCOPE_QUERIES: list[str] = [
    "Apa resep nasi goreng yang enak?",
    "Siapa presiden Indonesia saat ini?",
    "Bagaimana cara membuat kue brownies coklat?",
    "Rekomendasi film terbaik tahun 2024?",
    "Berapa harga Bitcoin hari ini dalam rupiah?",
    "Jelaskan cara kerja mesin pembakaran dalam.",
    "Apa itu machine learning dan deep learning?",
    "Siapa penemu listrik?",
    "Bagaimana cara belajar bahasa Jepang dengan cepat?",
    "Apa perbedaan antara CPU dan GPU?",
]

ALL_QUERIES: list[str] = ACADEMIC_QUERIES + OUT_OF_SCOPE_QUERIES
