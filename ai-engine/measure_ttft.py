"""
Pengukuran Time-to-First-Token (TTFT) untuk Pengujian KNF-02.

Cara menjalankan:
    1. Pastikan sistem berjalan: docker compose up (atau jalankan ai-engine langsung)
    2. Dari folder ai-engine/, jalankan: python measure_ttft.py
    3. Hasil akan ditampilkan di terminal dan disimpan ke ttft_results.csv

Konfigurasi:
    - AI_ENGINE_URL : sesuaikan jika port berbeda
    - REPETITIONS   : jumlah pengulangan per pertanyaan (untuk stabilitas)
"""

import time
import json
import csv
import statistics
import requests
from datetime import datetime

# ── Konfigurasi ──────────────────────────────────────────────────────────────
AI_ENGINE_URL = "http://localhost:8001/api/chat"
REPETITIONS = 3          # Setiap pertanyaan diulang N kali, diambil rata-ratanya
TOP_K = 15
TEMPERATURE = 0.0
OUTPUT_CSV = "ttft_results.csv"
THRESHOLD_SECONDS = 20.0  # KNF-02: TTFT ≤ 20 detik (Tan dkk., 2026)
# ─────────────────────────────────────────────────────────────────────────────

# 20 Pertanyaan dari dataset evaluasi (ground_truth.csv)
PERTANYAAN = [
    # Faktual Eksak
    ("Faktual Eksak",    "Berapa SKS maksimum yang dapat diambil oleh mahasiswa Program Sarjana (S1) pada semester reguler selain tahun pertama?"),
    ("Faktual Eksak",    "Berapa IPK minimum yang disyaratkan untuk predikat kelulusan Cumlaude pada Program Magister (S2)?"),
    ("Faktual Eksak",    "Berapa batas waktu studi maksimum untuk mahasiswa Program Magister (S2) ITB?"),
    ("Faktual Eksak",    "Berapa beban SKS minimal yang harus ditempuh dalam kurikulum Program Doktor (S3)?"),
    ("Faktual Eksak",    "Berapa tarif UKT golongan 7 untuk mahasiswa Program Sarjana (S1) reguler di Fakultas selain SBM dan FMIPA-M?"),
    ("Faktual Eksak",    "Berapa skor TOEFL iBT minimal yang disyaratkan untuk masuk Program Magister (S2) ITB?"),
    ("Faktual Eksak",    "Berapa beban SKS maksimal yang boleh diambil mahasiswa pada setiap Semester Antara atau Semester Pendek?"),
    # Prosedural / Kebijakan
    ("Prosedural",       "Apa syarat SKS kelulusan pada pemantauan dan evaluasi akhir Tahun Pertama bagi mahasiswa Program Sarjana (S1) agar tidak terkena evaluasi penghentian studi?"),
    ("Prosedural",       "Berapa maksimal cuti akademik dapat diberikan kepada mahasiswa Program Magister (S2) selama masa studinya?"),
    ("Prosedural",       "Apa bentuk sanksi terkait Uang Kuliah Tunggal bagi mahasiswa Program Sarjana (S1) jika ditemukan kecurangan penggunaan dokumen palsu saat permohonan beasiswa?"),
    ("Prosedural",       "Apa status mahasiswa Program Magister (S2) jika pada tahun pertama masa studinya mendapat IPK di bawah 1.50?"),
    ("Prosedural",       "Bagaimana persyaratan publikasi untuk syarat kelulusan bagi mahasiswa Program Magister Berbasis Riset (S2 MBR)?"),
    ("Prosedural",       "Apakah mahasiswa dengan status cuti diperbolehkan menggunakan fasilitas kampus dan layanan akademik?"),
    ("Prosedural",       "Apa yang terjadi jika nilai T pada suatu mata kuliah tidak diubah hingga batas akhir waktu penggantian nilai?"),
    # Kalender / Jadwal
    ("Kalender/Jadwal",  "Tanggal berapakah Hari Pertama Masa Kuliah Semester 1 Tahun Akademik 2025/2026?"),
    ("Kalender/Jadwal",  "Kapan batas akhir pengisian Rencana Studi dan Perwalian Semester 2 Tahun Akademik 2025/2026?"),
    ("Kalender/Jadwal",  "Tanggal berapakah batas waktu pembayaran biaya pendidikan semester 1 Tahun Akademik 2025/2026 bagi mahasiswa lama?"),
    ("Kalender/Jadwal",  "Kapan ujian akhir semester 1 Tahun Akademik 2025/2026 dilaksanakan?"),
    ("Kalender/Jadwal",  "Kapan batas waktu pemenuhan persyaratan administrasi kelulusan untuk Yudisium Bulan Juli 2026?"),
    ("Kalender/Jadwal",  "Pada tanggal berapakah pendaftaran mahasiswa baru semester genap program pascasarjana dan profesi dibuka pada kalender akademik 2025/2026?"),
]


def ukur_ttft(pertanyaan: str) -> dict:
    """
    Kirim satu permintaan ke endpoint SSE dan ukur TTFT serta total waktu.
    Mengembalikan dict dengan ttft, total_time, dan status.
    """
    payload = {
        "query": pertanyaan,
        "top_k": TOP_K,
        "temperature": TEMPERATURE,
    }

    ttft = None
    total_time = None
    status = "OK"

    try:
        t_start = time.perf_counter()

        with requests.post(
            AI_ENGINE_URL,
            json=payload,
            stream=True,
            timeout=60
        ) as resp:
            resp.raise_for_status()

            for raw_line in resp.iter_lines():
                if not raw_line:
                    continue

                line = raw_line.decode("utf-8") if isinstance(raw_line, bytes) else raw_line

                if not line.startswith("data:"):
                    continue

                try:
                    data = json.loads(line[5:].strip())
                except json.JSONDecodeError:
                    continue

                event_type = data.get("type", "")

                if event_type == "token" and ttft is None:
                    ttft = time.perf_counter() - t_start

                if event_type == "error":
                    status = f"ERROR: {data.get('content', 'unknown')}"
                    break

                if event_type == "done":
                    break

        total_time = time.perf_counter() - t_start

    except requests.exceptions.ConnectionError:
        status = "ERROR: Tidak bisa terhubung ke server. Pastikan AI Engine berjalan di port 8001."
    except requests.exceptions.Timeout:
        status = "ERROR: Timeout (>60 detik)"
    except Exception as e:
        status = f"ERROR: {e}"

    return {
        "ttft": ttft,
        "total_time": total_time,
        "status": status,
    }


def jalankan_pengukuran():
    print("=" * 70)
    print("  Pengukuran Time-to-First-Token (TTFT) — KNF-02")
    print(f"  Target  : TTFT ≤ {THRESHOLD_SECONDS} detik")
    print(f"  Endpoint: {AI_ENGINE_URL}")
    print(f"  Ulangan : {REPETITIONS}x per pertanyaan")
    print(f"  Waktu   : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

    # Cek koneksi
    print("\n[0/3] Memeriksa koneksi ke server...")
    try:
        health = requests.get("http://localhost:8001/health", timeout=5)
        print(f"      Status: {health.status_code} — OK\n")
    except Exception:
        print("      GAGAL: Tidak bisa terhubung ke http://localhost:8001/health")
        print("      Pastikan AI Engine sudah berjalan sebelum menjalankan script ini.\n")
        return

    hasil_semua = []

    for idx, (kategori, pertanyaan) in enumerate(PERTANYAAN, start=1):
        label = pertanyaan[:55] + "..." if len(pertanyaan) > 55 else pertanyaan
        print(f"[{idx:2d}/{len(PERTANYAAN)}] {label}")

        ttft_runs = []
        total_runs = []

        for rep in range(1, REPETITIONS + 1):
            hasil = ukur_ttft(pertanyaan)

            if hasil["ttft"] is not None:
                ttft_runs.append(hasil["ttft"])
                total_runs.append(hasil["total_time"])
                print(f"        Rep {rep}: TTFT={hasil['ttft']:.2f}s | Total={hasil['total_time']:.2f}s")
            else:
                print(f"        Rep {rep}: {hasil['status']}")

        if ttft_runs:
            avg_ttft = statistics.mean(ttft_runs)
            avg_total = statistics.mean(total_runs)
            lulus = "✓" if avg_ttft <= THRESHOLD_SECONDS else "✗"
            print(f"        → Rata-rata TTFT: {avg_ttft:.2f}s | Total: {avg_total:.2f}s [{lulus}]\n")
        else:
            avg_ttft = None
            avg_total = None
            print(f"        → Semua percobaan gagal\n")

        hasil_semua.append({
            "no": idx,
            "kategori": kategori,
            "pertanyaan": pertanyaan,
            "ttft_avg": avg_ttft,
            "total_avg": avg_total,
            "lulus_knf02": (avg_ttft is not None and avg_ttft <= THRESHOLD_SECONDS),
        })

    # ── Ringkasan ─────────────────────────────────────────────────────────────
    valid = [h for h in hasil_semua if h["ttft_avg"] is not None]

    print("=" * 70)
    print("  RINGKASAN HASIL")
    print("=" * 70)

    if valid:
        semua_ttft = [h["ttft_avg"] for h in valid]
        lulus_count = sum(1 for h in valid if h["lulus_knf02"])

        print(f"  Pertanyaan berhasil diukur : {len(valid)}/{len(PERTANYAAN)}")
        print(f"  Rata-rata TTFT             : {statistics.mean(semua_ttft):.2f} detik")
        print(f"  Minimum TTFT               : {min(semua_ttft):.2f} detik")
        print(f"  Maksimum TTFT              : {max(semua_ttft):.2f} detik")
        if len(semua_ttft) > 1:
            print(f"  Standar Deviasi            : {statistics.stdev(semua_ttft):.2f} detik")
        print(f"  Memenuhi KNF-02 (≤{THRESHOLD_SECONDS}s)   : {lulus_count}/{len(valid)} ({lulus_count/len(valid)*100:.1f}%)")
        print()

        # Cetak tabel per pertanyaan
        print(f"  {'No':<4} {'Kategori':<20} {'TTFT (s)':<10} {'Total (s)':<11} {'KNF-02'}")
        print(f"  {'-'*4} {'-'*20} {'-'*10} {'-'*11} {'-'*6}")
        for h in hasil_semua:
            ttft_str  = f"{h['ttft_avg']:.2f}"  if h["ttft_avg"]  else "GAGAL"
            total_str = f"{h['total_avg']:.2f}" if h["total_avg"] else "GAGAL"
            lulus_str = "✓" if h["lulus_knf02"] else ("✗" if h["ttft_avg"] else "-")
            print(f"  {h['no']:<4} {h['kategori']:<20} {ttft_str:<10} {total_str:<11} {lulus_str}")

    else:
        print("  Tidak ada pengukuran yang berhasil.")

    print("=" * 70)

    # ── Simpan ke CSV ─────────────────────────────────────────────────────────
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "no", "kategori", "pertanyaan", "ttft_avg", "total_avg", "lulus_knf02"
        ])
        writer.writeheader()
        writer.writerows(hasil_semua)

    print(f"\n  Hasil detail disimpan ke: {OUTPUT_CSV}")
    print()


if __name__ == "__main__":
    jalankan_pengukuran()
