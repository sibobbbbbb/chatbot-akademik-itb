# Load Testing — chatbot-akademik-itb

Panduan lengkap menjalankan tiga konfigurasi load test, mengumpulkan metrik, dan menganalisis hasilnya.

> **PENTING**: Semua pengujian dilakukan LOKAL saja. Jangan arahkan ke `chat.six.itb.ac.id` atau lingkungan produksi mana pun.

---

## Prasyarat

```
pip install locust matplotlib
docker compose version        # v2+
```

Pastikan semua container sudah berjalan dari branch `Feat/integration`:

```powershell
.\scripts\dev.ps1 up
```

---

## Tiga Konfigurasi Pengujian

### Konfigurasi 1 — Sistem Utuh + Mock LLM (UTAMA)

Cocok untuk: kapasitas, latensi end-to-end, konsumsi resource.

Mock LLM berjalan sebagai service Docker terpisah (`llm-mock`). Core-ai dikonfigurasi via env-override untuk memanggil mock alih-alih OpenRouter. Snapshot selalu ditulis (worst-case).

**Langkah:**

```powershell
# Terminal 1 — naik-kan sistem dengan override
docker compose -f docker-compose.yml -f loadtest/docker-compose.loadtest.yml up -d

# Tunggu health check llm-mock
docker compose ps

# Terminal 2 — kumpulkan resource stats (jalankan SEBELUM locust)
$runDir = "loadtest/results/run_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
.\loadtest\collect_stats.ps1 -RunDir $runDir -IntervalSeconds 5

# Terminal 3 — jalankan locust
cd loadtest
locust -f locustfile.py --host http://localhost:8000 `
       --csv=$runDir/locust --csv-full-history --headless --run-time 20m

# Setelah selesai — ekstrak latency log (--since agar tidak tercampur run lama)
$startTime = Get-Content "$runDir/start_time.txt"
docker logs chatbot-backend --since $startTime 2>&1 | `
    ForEach-Object { if ($_ -match '\{.+\}') { $Matches[0] } } | `
    Where-Object { $_ } | `
    Out-File "$runDir/latency.jsonl" -Encoding utf8
```

### Konfigurasi 2 — LLM Asli, Skala Kecil

Cocok untuk: validasi akurasi timing, baseline latensi LLM nyata.

Gunakan stack normal (tanpa override) dengan `ENVIRONMENT=development`. Batasi ke maksimal 5 users.

```powershell
# Pastikan ai-engine/.env berisi OPENROUTER_API_KEY yang valid
.\scripts\dev.ps1 up

$runDir = "loadtest/results/run_realllm_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
.\loadtest\collect_stats.ps1 -RunDir $runDir

# Terminal terpisah
cd loadtest
locust -f locustfile.py --host http://localhost:8000 `
       --csv=$runDir/locust --csv-full-history --headless --run-time 5m --users 5 --spawn-rate 1

$startTime = Get-Content "$runDir/start_time.txt"
docker logs chatbot-backend --since $startTime 2>&1 | `
    ForEach-Object { if ($_ -match '\{.+\}') { $Matches[0] } } | `
    Where-Object { $_ } | Out-File "$runDir/latency.jsonl" -Encoding utf8
```

### Konfigurasi 3 — Backend Isolated (opsional)

Cocok untuk: mengisolasi overhead API layer tanpa AI pipeline.

Set `USE_AI_STUB=1` di `backend/.env` (stub sudah ada di `tests/`), rebuild backend, lalu jalankan locust seperti biasa.

---

## Profil Locust

| Profil | Env var | Think time | Cocok untuk |
|--------|---------|-----------|-------------|
| `realistic` | `LOCUST_PROFILE=realistic` (default) | 1–5 detik | Simulasi user nyata |
| `stress` | `LOCUST_PROFILE=stress` | 0 detik | Temukan titik saturasi |

Contoh stress mode:
```powershell
$env:LOCUST_PROFILE = "stress"
locust -f locustfile.py --host http://localhost:8000 --headless ...
```

---

## SLO Target

| Metrik | Target |
|--------|--------|
| p95 TTFT | ≤ 3.0 detik |
| p95 Total stream | ≤ 15.0 detik |
| Error rate | < 1% |

---

## Menganalisis Hasil

```powershell
python loadtest/analyze.py --run-dir loadtest/results/run_<TIMESTAMP>

# Ubah SLO TTFT (default 3.0 detik)
python loadtest/analyze.py --run-dir loadtest/results/run_<TIMESTAMP> --slo-p95-ttft-s 5.0

# Skip grafik (tanpa matplotlib)
python loadtest/analyze.py --run-dir loadtest/results/run_<TIMESTAMP> --no-plots
```

Output yang dihasilkan:
- `report.txt` — tabel breakdown latensi, latensi vs konkurensi, utilisasi resource, rekomendasi spek
- `plots/latency_throughput.png` — grafik latensi & throughput vs level users
- `plots/cpu_over_time.png` — CPU per container sepanjang test

---

## Struktur File

```
loadtest/
├── README.md                        # File ini
├── locustfile.py                    # Harness Locust + SteppedLoadShape
├── queries.py                       # Dataset dari ground_truth.csv + out-of-scope
├── analyze.py                       # Pengolah hasil -> tabel + grafik + rekomendasi spek
├── collect_stats.ps1                # Sampler docker stats + pg_stat_activity ke CSV
├── docker-compose.loadtest.yml      # Override: llm-mock service + env overrides
├── mock_llm/
│   ├── server.py                    # Mock LLM OpenAI-compatible (FastAPI, port 9999)
│   ├── requirements.txt
│   └── Dockerfile
└── results/
    └── run_YYYYMMDD_HHmmss/         # Satu direktori per run
        ├── latency.jsonl            # Diekstrak dari docker logs (lihat langkah di atas)
        ├── locust_stats.csv         # Summary per endpoint
        ├── locust_stats_history.csv # Timeseries per user level
        ├── docker_stats.csv         # CPU/mem per container per sample
        ├── pg_connections.csv       # Koneksi PostgreSQL per sample
        ├── report.txt               # Output analyze.py
        └── plots/
            ├── latency_throughput.png
            └── cpu_over_time.png
```

---

## Format Data yang Dikumpulkan

### latency.jsonl (dari backend log `latency` logger)

Satu JSON object per baris, dihasilkan di `_save_bot_msg` setelah setiap request selesai:

```json
{"type":"latency","req_id":"a1b2c3d4","session_id":"uuid","t_to_sources_s":0.42,"t_ttft_s":0.85,"t_stream_s":3.21,"t_snapshot_s":0.07,"n_sources":3}
```

### docker_stats.csv

```
timestamp,container,cpu_pct,mem_usage_mib,mem_limit_mib,mem_pct,net_rx_mb,net_tx_mb
2026-06-29T14:35:00,chatbot-backend,12.3,180.5,512.0,35.2,1.2,0.8
```

### pg_connections.csv

```
timestamp,active_connections,idle_connections,total_connections,max_connections
2026-06-29T14:35:00,8,12,20,100
```

---

## Keamanan

- Seluruh pengujian lokal — tidak ada traffic ke endpoint produksi
- `LATENCY_LOG=1` diset HANYA di `docker-compose.loadtest.yml`, default mati di `.env` prod
- `OPENROUTER_API_KEY=mock-key-loadtest` diset di override — bukan API key nyata
- Jangan commit file `loadtest/results/` (sudah di `.gitignore`) atau file `.env` dengan secret nyata
