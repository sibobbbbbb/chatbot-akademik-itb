"""
Analisis hasil load test — menggabungkan log latensi backend, CSV Locust,
dan CSV docker stats menjadi tabel + grafik + rekomendasi spek server.

Cara pakai:
    python loadtest/analyze.py --run-dir loadtest/results/run_20260629_143000

Input yang diharapkan di <run-dir>/:
    latency.jsonl              — diekstrak dari docker logs (lihat README)
    locust_stats_history.csv   — dari locust --csv=<prefix>
    locust_stats.csv           — idem
    docker_stats.csv           — dari collect_stats.ps1
    pg_connections.csv         — idem

Output:
    <run-dir>/report.txt       — tabel teks semua analisis
    <run-dir>/plots/           — grafik PNG (opsional, butuh matplotlib)
"""

import argparse
import csv
import json
import math
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

# ── CLI ───────────────────────────────────────────────────────────────────────

def _cli() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Analisis hasil load test chatbot-akademik-itb")
    p.add_argument("--run-dir", required=True, help="Direktori hasil run")
    p.add_argument("--slo-p95-ttft-s", type=float, default=3.0,
                   help="SLO target p95 TTFT dalam detik (default 3.0)")
    p.add_argument("--no-plots", action="store_true", help="Skip pembuatan grafik PNG")
    return p.parse_args()


# ── I/O helpers ───────────────────────────────────────────────────────────────

def _load_latency_jsonl(path: Path) -> list[dict]:
    """
    Muat latency.jsonl dengan toleransi prefix log ("HH:MM:SS | INFO | latency | ").
    Windowing per-run dilakukan oleh 'docker logs --since' saat ekstraksi,
    bukan di sini — menghindari masalah perbandingan UTC vs lokal.
    """
    records = []
    if not path.exists():
        return records
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            # Strip prefix log sebelum '{' pertama
            brace = line.find("{")
            if brace == -1:
                continue
            try:
                obj = json.loads(line[brace:])
                if obj.get("type") == "latency":
                    records.append(obj)
            except json.JSONDecodeError:
                pass
    return records


def _load_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ── Math helpers ──────────────────────────────────────────────────────────────

def _sfloat(v) -> float | None:
    try:
        return float(v)
    except (ValueError, TypeError):
        return None


def _get_user_count(row: dict) -> float | None:
    # Locust versi berbeda pakai "User count" atau "User Count"
    return _sfloat(row.get("User count") or row.get("User Count"))


def _pct(values: list[float], p: int) -> float:
    if not values:
        return float("nan")
    s = sorted(values)
    idx = max(0, int(len(s) * p / 100) - 1)
    return s[idx]


def _fmt(v, d=2) -> str:
    if v is None or v != v:
        return "N/A"
    return f"{v:.{d}f}"


# ── A: Breakdown latensi dari backend log ─────────────────────────────────────

def analyze_latency_breakdown(records: list[dict]) -> str:
    if not records:
        return "=== A. Breakdown Latensi Backend ===\nTidak ada data latency.jsonl.\n\n"

    fields = [
        ("t_to_sources_s", "Waktu ke sources (retrieval+rerank) [s]"),
        ("t_ttft_s",        "TTFT — waktu ke token pertama [s]"),
        ("t_stream_s",      "Durasi total stream [s]"),
        ("t_snapshot_s",    "Durasi tulis snapshot DB [s]"),
    ]

    lines = ["=== A. Breakdown Latensi Backend (dari latency.jsonl) ===\n"]
    hdr = f"{'Metrik':<44} {'p50':>7} {'p90':>7} {'p95':>7} {'mean':>7} {'N':>5}"
    lines.append(hdr)
    lines.append("-" * len(hdr))

    for key, label in fields:
        vals = [r[key] for r in records if r.get(key) is not None]
        if not vals:
            lines.append(f"{label:<44} {'N/A':>7} {'N/A':>7} {'N/A':>7} {'N/A':>7} {0:>5}")
            continue
        lines.append(
            f"{label:<44} {_fmt(_pct(vals,50)):>7} {_fmt(_pct(vals,90)):>7}"
            f" {_fmt(_pct(vals,95)):>7} {_fmt(statistics.mean(vals)):>7} {len(vals):>5}"
        )

    lines.append("")
    return "\n".join(lines) + "\n"


# ── B: Latensi vs Konkurensi — SISI SERVER (latency.jsonl) ──────────────────

def _parse_ts(ts_str: str) -> datetime | None:
    for fmt in ("%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(ts_str, fmt)
        except ValueError:
            continue
    return None


def _concurrency_bucket(c: int) -> str:
    if c <= 1:  return "1"
    if c <= 2:  return "2"
    if c <= 3:  return "3"
    if c <= 5:  return "5"
    if c <= 8:  return "8"
    if c <= 10: return "10"
    if c <= 15: return "15"
    if c <= 20: return "20"
    return ">20"


_BUCKET_ORDER = ["1", "2", "3", "5", "8", "10", "15", "20", ">20"]
_SLO_SOURCES_S = 20.0


def analyze_server_concurrency(records: list[dict]) -> str:
    header = "=== B. Latensi vs Konkurensi — SISI SERVER (dari latency.jsonl) ===\n"
    if not records:
        return header + "Tidak ada data latency.jsonl.\n\n"

    enriched = []
    for r in records:
        ts_str   = r.get("ts")
        t_stream = r.get("t_stream_s")
        if not ts_str or t_stream is None:
            continue
        end_t = _parse_ts(str(ts_str))
        if end_t is None:
            continue
        t_s = float(t_stream)
        start_t = end_t - timedelta(seconds=t_s)
        mid_t   = start_t + timedelta(seconds=t_s / 2)
        enriched.append({
            "start":          start_t,
            "end":            end_t,
            "mid":            mid_t,
            "t_to_sources_s": float(r["t_to_sources_s"]) if r.get("t_to_sources_s") is not None else None,
        })

    if not enriched:
        return header + "Tidak ada record dengan field 'ts' dan 't_stream_s' yang valid.\n\n"

    bucket_sources: dict[str, list[float]] = defaultdict(list)
    bucket_n:       dict[str, int]         = defaultdict(int)

    for i, rec in enumerate(enriched):
        mid = rec["mid"]
        c = 1 + sum(
            1 for j, other in enumerate(enriched)
            if j != i and other["start"] <= mid <= other["end"]
        )
        b = _concurrency_bucket(c)
        bucket_n[b] += 1
        if rec["t_to_sources_s"] is not None:
            bucket_sources[b].append(rec["t_to_sources_s"])

    lines = [
        header,
        f"  SLO: p95 t_to_sources_s ≤ {_SLO_SOURCES_S:.0f}s  |  N total = {len(enriched)}\n",
    ]
    hdr = f"{'Konk.':>6} {'n':>5} {'p50 src(s)':>11} {'p95 src(s)':>11} {'SLO≤20s':>9}"
    lines.append(hdr)
    lines.append("-" * len(hdr))

    for b in _BUCKET_ORDER:
        n = bucket_n.get(b, 0)
        if n == 0:
            continue
        vals = bucket_sources.get(b, [])
        p50  = _pct(vals, 50) if vals else float("nan")
        p95  = _pct(vals, 95) if vals else float("nan")
        slo  = ("✓" if p95 == p95 and p95 <= _SLO_SOURCES_S
                else ("✗" if p95 == p95 else "N/A"))
        lines.append(f"{b:>6} {n:>5} {_fmt(p50):>11} {_fmt(p95):>11} {slo:>9}")

    lines.append(
        "\n  Metodologi: start = ts − t_stream_s | end = ts | mid = (start+end)/2"
        "\n  Konkurensi = 1 + jumlah record lain yang [start,end]-nya memuat mid record ini.\n"
    )
    return "\n".join(lines) + "\n"


# ── B-ref: tabel sisi klien dari Locust (referensi saja) ─────────────────────

def analyze_locust_by_level(history_rows: list[dict], slo_p95: float) -> str:
    if not history_rows:
        return "=== B. Latensi vs Konkurensi ===\nTidak ada data locust_stats_history.csv.\n\n"

    stream_rows = [r for r in history_rows if r.get("Name") == "/api/v1/chat/stream"]
    ttft_rows   = [r for r in history_rows if r.get("Name") == "[sse] time_to_first_token (TTFT)"]

    if not ttft_rows:
        return (
            "=== B. Latensi vs Konkurensi ===\n"
            "Tidak ada baris '[sse] time_to_first_token (TTFT)' di locust_stats_history.csv.\n"
            "Pastikan Locust dijalankan dengan flag --csv-full-history.\n\n"
        )

    lvl_total_p95: dict[int, list[float]] = defaultdict(list)
    lvl_ttft_p50:  dict[int, list[float]] = defaultdict(list)
    lvl_ttft_p95:  dict[int, list[float]] = defaultdict(list)
    lvl_rps:       dict[int, list[float]] = defaultdict(list)

    for r in stream_rows:
        u = _get_user_count(r)
        p95 = _sfloat(r.get("95%"))
        rps = _sfloat(r.get("Requests/s"))
        if u and p95:
            lvl_total_p95[int(u)].append(p95 / 1000)
        if u and rps:
            lvl_rps[int(u)].append(rps)

    for r in ttft_rows:
        u = _get_user_count(r)
        p50 = _sfloat(r.get("50%"))
        p95 = _sfloat(r.get("95%"))
        if u:
            if p50:
                lvl_ttft_p50[int(u)].append(p50 / 1000)
            if p95:
                lvl_ttft_p95[int(u)].append(p95 / 1000)

    all_levels = sorted(lvl_ttft_p95.keys())
    if not all_levels:
        return "=== B. Latensi vs Konkurensi ===\nTidak ada data p95 TTFT per user level.\n\n"

    lines = [
        "=== B-ref. Latensi vs User Level — SISI KLIEN (dari locust_stats_history.csv) ===\n",
        "  [REFERENSI SAJA — nilai TTFT Locust menggelembung akibat artefak TTFB dan",
        "   binning interval. Gunakan tabel B di atas (sisi server) sebagai metrik utama.]\n",
    ]
    hdr = (f"{'Users':>6} {'p50 TTFT(s)':>12} {'p95 TTFT(s)':>12} "
           f"{'p95 TTFB(s)':>12} {'RPS':>7} {f'SLO≤{slo_p95}s':>9}")
    lines.append(hdr)
    lines.append("-" * len(hdr))

    for u in all_levels:
        p50_ttft  = statistics.mean(lvl_ttft_p50[u])  if lvl_ttft_p50.get(u)  else None
        p95_ttft  = statistics.mean(lvl_ttft_p95[u])  if lvl_ttft_p95.get(u)  else None
        p95_ttfb  = statistics.mean(lvl_total_p95[u]) if lvl_total_p95.get(u) else None
        mean_rps  = statistics.mean(lvl_rps[u])        if lvl_rps.get(u)       else None
        slo = ("✓" if p95_ttft is not None and p95_ttft <= slo_p95
               else ("✗" if p95_ttft is not None else "N/A"))
        lines.append(
            f"{u:>6} {_fmt(p50_ttft):>12} {_fmt(p95_ttft):>12}"
            f" {_fmt(p95_ttfb):>12} {_fmt(mean_rps,1):>7} {slo:>9}"
        )

    lines.append(
        "\n  Catatan: TTFB = waktu Locust dari kirim request hingga terima header SSE (~koneksi)."
        "\n  Durasi stream penuh (t_stream_s) dan breakdown per tahap tersedia di Bagian A.\n"
    )
    return "\n".join(lines) + "\n"


# ── C & D: Utilisasi resource per kontainer ───────────────────────────────────

def analyze_resource_utilization(docker_rows: list[dict], pg_rows: list[dict]) -> str:
    if not docker_rows:
        return "=== C & D. Utilisasi Resource ===\nTidak ada data docker_stats.csv.\n\n"

    lines = ["=== C & D. Utilisasi Resource per Kontainer ===\n"]
    containers = sorted(set(r["container"] for r in docker_rows if r.get("container")))

    hdr = f"{'Kontainer':<26} {'CPU p95%':>9} {'CPU max%':>9} {'Mem p95 MiB':>12} {'Mem p95%':>9}"
    lines.append(hdr)
    lines.append("-" * len(hdr))

    cpu_p95_map: dict[str, float] = {}
    for c in containers:
        rows_c = [r for r in docker_rows if r.get("container") == c]
        cpu_v = [x for x in (_sfloat(r.get("cpu_pct")) for r in rows_c) if x is not None]
        mem_v = [x for x in (_sfloat(r.get("mem_usage_mib")) for r in rows_c) if x is not None]
        mp_v  = [x for x in (_sfloat(r.get("mem_pct")) for r in rows_c) if x is not None]
        p95_cpu = _pct(cpu_v, 95)
        cpu_p95_map[c] = p95_cpu
        lines.append(
            f"{c:<26} {_fmt(p95_cpu):>9} {_fmt(max(cpu_v) if cpu_v else float('nan')):>9}"
            f" {_fmt(_pct(mem_v, 95)):>12} {_fmt(_pct(mp_v, 95)):>9}"
        )

    lines.append("")
    if cpu_p95_map:
        bottleneck = max(cpu_p95_map, key=lambda k: cpu_p95_map[k] if cpu_p95_map[k] == cpu_p95_map[k] else -1)
        lines.append(f"  → Bottleneck CPU p95: {bottleneck} ({_fmt(cpu_p95_map[bottleneck])}%)")

    if pg_rows:
        active_v = [x for x in (_sfloat(r.get("active_connections")) for r in pg_rows) if x is not None]
        max_conn = next((_sfloat(r.get("max_connections")) for r in pg_rows if r.get("max_connections")), None)
        lines.append(f"  → PG koneksi aktif: p50={_fmt(_pct(active_v,50),0)}  p95={_fmt(_pct(active_v,95),0)}  max_connections={_fmt(max_conn,0)}")

    lines.append("")
    return "\n".join(lines) + "\n"


# ── E: Rekomendasi spek ───────────────────────────────────────────────────────

def recommend_specs(history_rows: list[dict], docker_rows: list[dict], slo_p95: float) -> str:
    lines = ["=== E. Rekomendasi Spesifikasi Server ===\n"]
    lines.append(
        "  CAVEAT: CPU% relatif terhadap host pengujian.\n"
        "  Core minimum = 2 × (cpu_p95/100) × <jumlah-core-host>.\n"
        "  llm-mock tidak ada di prod — diganti LLM cloud provider.\n"
    )

    ttft_rows = [r for r in history_rows if r.get("Name") == "[sse] time_to_first_token (TTFT)"]
    lvl_ttft: dict[int, list[float]] = defaultdict(list)
    for r in ttft_rows:
        u = _get_user_count(r)
        p = _sfloat(r.get("95%"))
        if u and p:
            lvl_ttft[int(u)].append(p / 1000)

    if not lvl_ttft:
        lines.append(
            "\n  [Tidak ada data TTFT — pastikan Locust dijalankan dengan --csv-full-history]\n"
        )
        return "\n".join(lines) + "\n"

    max_ok = 0
    saturation = None
    for u in sorted(lvl_ttft.keys()):
        mean_p95 = statistics.mean(lvl_ttft[u])
        if mean_p95 <= slo_p95:
            max_ok = u
        elif saturation is None:
            saturation = u

    lines.append(f"  SLO target : p95 TTFT ≤ {slo_p95:.1f}s")
    if saturation and max_ok:
        lines.append(f"  Kapasitas  : SLO terpenuhi hingga ~{max_ok} concurrent users")
        lines.append(f"  Knee       : SLO dilanggar mulai ~{saturation} users")
    elif saturation and not max_ok:
        first = sorted(lvl_ttft.keys())[0]
        lines.append(f"  Kapasitas  : SLO tidak terpenuhi bahkan di level terendah ({first} users)")
        lines.append(f"  Knee       : ~{saturation} users atau lebih rendah")
    elif max_ok and not saturation:
        lines.append(f"  Kapasitas  : SLO terpenuhi di semua level yang diuji (hingga ~{max_ok} users)")
        lines.append(f"  Knee       : tidak terdeteksi — naikkan jumlah users untuk menemukan batas")

    # Turunkan rekomendasi dari resource usage di titik knee (atau max_ok jika tidak ada knee)
    ref_level = saturation or max_ok
    if docker_rows and ref_level:
        containers = sorted(set(r["container"] for r in docker_rows if r.get("container")))
        lines.append(f"\n  Utilisasi di titik referensi (~{ref_level} users, p95 keseluruhan run):")
        hdr = f"    {'Kontainer':<26} {'CPU p95%':>9} {'Mem p95 MiB':>12} {'Rekomendasi RAM':>15}"
        lines.append(hdr)
        lines.append("    " + "-" * (len(hdr) - 4))
        for c in containers:
            if "llm-mock" in c:
                continue
            rows_c = [r for r in docker_rows if r.get("container") == c]
            cpu_v = [x for x in (_sfloat(r.get("cpu_pct")) for r in rows_c) if x is not None]
            mem_v = [x for x in (_sfloat(r.get("mem_usage_mib")) for r in rows_c) if x is not None]
            if not cpu_v:
                continue
            cpu_p95 = _pct(cpu_v, 95)
            mem_p95 = _pct(mem_v, 95) if mem_v else float("nan")
            mem_rec = f"≥{math.ceil(mem_p95 * 2 / 1024)} GiB" if mem_p95 == mem_p95 else "N/A"
            lines.append(
                f"    {c:<26} {_fmt(cpu_p95):>9} {_fmt(mem_p95):>12} {mem_rec:>15}"
            )
        lines.append(
            "\n  Catatan:\n"
            "  · backend (async I/O): CPU rendah; bottleneck umumnya di DB connection pool.\n"
            "  · core-ai (CPU-bound, reranker): alokasikan core lebih besar dari angka p95.\n"
            "  · Semua angka RAM sudah 2× headroom dari p95 observasi.\n"
        )
    elif not docker_rows:
        lines.append(
            "\n  [docker_stats.csv tidak ada — jalankan collect_stats.ps1 saat load test]\n"
            "  Tanpa data resource, rekomendasi tidak dapat diturunkan dari hasil nyata.\n"
        )
    return "\n".join(lines) + "\n"


# ── Plots ─────────────────────────────────────────────────────────────────────

def make_plots(history_rows: list[dict], docker_rows: list[dict],
               out_dir: Path, slo_p95: float):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("  [skip] matplotlib tidak terinstall — pip install matplotlib")
        return

    out_dir.mkdir(parents=True, exist_ok=True)

    stream_rows = [r for r in history_rows if r.get("Name") == "/api/v1/chat/stream"]
    ttft_rows   = [r for r in history_rows if r.get("Name") == "[sse] time_to_first_token (TTFT)"]

    lvl_total: dict[int, list[float]] = defaultdict(list)
    lvl_ttft:  dict[int, list[float]] = defaultdict(list)
    lvl_rps:   dict[int, list[float]] = defaultdict(list)

    for r in stream_rows:
        u = _sfloat(r.get("User count"))
        p = _sfloat(r.get("95%"))
        rps = _sfloat(r.get("Requests/s"))
        if u and p:
            lvl_total[int(u)].append(p / 1000)
        if u and rps:
            lvl_rps[int(u)].append(rps)
    for r in ttft_rows:
        u = _sfloat(r.get("User count"))
        p = _sfloat(r.get("95%"))
        if u and p:
            lvl_ttft[int(u)].append(p / 1000)

    all_u = sorted(lvl_ttft.keys()) if lvl_ttft else sorted(lvl_total.keys())
    if all_u:
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

        def _mean_or_nan(d, k):
            return statistics.mean(d[k]) if d.get(k) else float("nan")

        y_total = [_mean_or_nan(lvl_total, u) for u in all_u]
        y_ttft  = [_mean_or_nan(lvl_ttft, u)  for u in all_u]

        ax1.plot(all_u, y_total, "b-o", label="p95 TTFB (s)")
        ax1.plot(all_u, y_ttft,  "g-s", label="p95 TTFT (s)")
        ax1.axhline(slo_p95, color="red", linestyle="--", label=f"SLO {slo_p95}s")
        ax1.set_xlabel("Concurrent Users")
        ax1.set_ylabel("Latensi (s)")
        ax1.set_title("Latensi vs Konkurensi")
        ax1.legend()
        ax1.grid(True, alpha=0.3)

        u_rps = sorted(lvl_rps.keys())
        ax2.plot(u_rps, [statistics.mean(lvl_rps[u]) for u in u_rps], "r-^", label="Throughput (req/s)")
        ax2.set_xlabel("Concurrent Users")
        ax2.set_ylabel("Requests/s")
        ax2.set_title("Throughput vs Konkurensi")
        ax2.legend()
        ax2.grid(True, alpha=0.3)

        plt.tight_layout()
        p1 = out_dir / "latency_throughput.png"
        plt.savefig(p1, dpi=150)
        plt.close()
        print(f"  Grafik: {p1}")

    # CPU per container over time
    if docker_rows:
        containers = sorted(set(r["container"] for r in docker_rows if r.get("container")))
        fig, ax = plt.subplots(figsize=(14, 5))
        for c in containers:
            rows_c = sorted([r for r in docker_rows if r.get("container") == c],
                            key=lambda r: r.get("timestamp", ""))
            cpu_v = [_sfloat(r.get("cpu_pct")) or 0 for r in rows_c]
            ax.plot(range(len(cpu_v)), cpu_v, label=c)
        ax.set_xlabel("Sample index")
        ax.set_ylabel("CPU %")
        ax.set_title("CPU per Kontainer selama Load Test")
        ax.legend()
        ax.grid(True, alpha=0.3)
        plt.tight_layout()
        p2 = out_dir / "cpu_over_time.png"
        plt.savefig(p2, dpi=150)
        plt.close()
        print(f"  Grafik: {p2}")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    # Force UTF-8 output so Unicode symbols render correctly on Windows consoles
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    args = _cli()
    run_dir = Path(args.run_dir)
    if not run_dir.exists():
        print(f"ERROR: direktori tidak ditemukan: {run_dir}")
        sys.exit(1)

    print(f"\nAnalisis run: {run_dir}\n")

    latency_records = _load_latency_jsonl(run_dir / "latency.jsonl")
    history_rows    = _load_csv(run_dir / "locust_stats_history.csv")
    docker_rows     = _load_csv(run_dir / "docker_stats.csv")
    pg_rows         = _load_csv(run_dir / "pg_connections.csv")

    print(f"  latency records  : {len(latency_records)}")
    print(f"  locust history   : {len(history_rows)} rows")
    print(f"  docker stats     : {len(docker_rows)} rows")
    print(f"  pg connections   : {len(pg_rows)} rows\n")

    report = "\n".join([
        analyze_latency_breakdown(latency_records),
        analyze_server_concurrency(latency_records),
        analyze_locust_by_level(history_rows, args.slo_p95_ttft_s),
        analyze_resource_utilization(docker_rows, pg_rows),
        recommend_specs(history_rows, docker_rows, args.slo_p95_ttft_s),
    ])

    report_path = run_dir / "report.txt"
    report_path.write_text(report, encoding="utf-8")
    print(report)
    print(f"Report disimpan: {report_path}")

    if not args.no_plots:
        print("\nMembuat grafik...")
        make_plots(history_rows, docker_rows, run_dir / "plots", args.slo_p95_ttft_s)


if __name__ == "__main__":
    main()
