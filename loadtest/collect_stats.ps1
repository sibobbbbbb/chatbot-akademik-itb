<#
.SYNOPSIS
    Sampling docker stats dan pg_stat_activity ke CSV selama load test berlangsung.

.DESCRIPTION
    Jalankan skrip ini di terminal terpisah SEBELUM memulai locust.
    Hentikan dengan Ctrl+C — skrip menulis header + rows sampai dihentikan.

    Output:
      <RunDir>/docker_stats.csv   — CPU/mem per kontainer per sample
      <RunDir>/pg_connections.csv — koneksi PostgreSQL aktif per sample

.PARAMETER RunDir
    Direktori run output. Default: loadtest/results/run_<timestamp>.
    Harus sama dengan yang dipakai analyze.py --run-dir.

.PARAMETER IntervalSeconds
    Jeda antar sample dalam detik (default: 5).

.EXAMPLE
    .\loadtest\collect_stats.ps1
    .\loadtest\collect_stats.ps1 -RunDir loadtest/results/run_20260629_143000 -IntervalSeconds 10
#>

param(
    [string]$RunDir = "",
    [int]$IntervalSeconds = 5
)

# ── Setup output directory ────────────────────────────────────────────────────

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
if (-not $RunDir) {
    $RunDir = Join-Path $PSScriptRoot "results\run_$timestamp"
}
New-Item -ItemType Directory -Force -Path $RunDir | Out-Null

$dockerCsv = Join-Path $RunDir "docker_stats.csv"
$pgCsv     = Join-Path $RunDir "pg_connections.csv"

# Tulis nama run dir dan timestamp mulai (dipakai untuk --since saat ekstrak log)
Set-Content -Path (Join-Path $RunDir "run_dir.txt") -Value $RunDir
(Get-Date -Format "yyyy-MM-ddTHH:mm:ss") | Set-Content (Join-Path $RunDir "start_time.txt")

Write-Host "Output dir : $RunDir"
Write-Host "Interval   : ${IntervalSeconds}s"
Write-Host "Tekan Ctrl+C untuk berhenti."
Write-Host ""

# ── Container yang dipantau ───────────────────────────────────────────────────
# chatbot-llm-mock hanya ada saat Konfigurasi 1 (compose loadtest override)

$CONTAINERS = @(
    "chatbot-backend",
    "chatbot-ai-engine",
    "chatbot-db",
    "chatbot-llm-mock"
)

# ── Kredensial PostgreSQL — dibaca dari backend/.env, tidak hardcoded ────────

$PG_USER = "admin"; $PG_PASSWORD = ""; $PG_DB = "chatbotdb"
$backendEnvPath = Join-Path $PSScriptRoot "..\backend\.env"
if (Test-Path $backendEnvPath) {
    foreach ($line in Get-Content $backendEnvPath) {
        if ($line -match '^POSTGRES_USER=(.+)$')     { $PG_USER     = $Matches[1].Trim('"') }
        if ($line -match '^POSTGRES_PASSWORD=(.+)$') { $PG_PASSWORD = $Matches[1].Trim('"') }
        if ($line -match '^POSTGRES_DB=(.+)$')       { $PG_DB       = $Matches[1].Trim('"') }
    }
}

# ── Unit conversion helpers ───────────────────────────────────────────────────

function ConvertTo-Mib {
    param([string]$val)
    if ($val -match '(\d+\.?\d*)\s*(GiB|GB)') { return [math]::Round([double]$Matches[1] * 1024, 2) }
    if ($val -match '(\d+\.?\d*)\s*(MiB|MB)') { return [math]::Round([double]$Matches[1], 2) }
    if ($val -match '(\d+\.?\d*)\s*(KiB|kB|KB)') { return [math]::Round([double]$Matches[1] / 1024, 4) }
    if ($val -match '(\d+\.?\d*)\s*B')  { return [math]::Round([double]$Matches[1] / 1048576, 6) }
    return "0"
}

function ConvertTo-Mb {
    param([string]$val)
    if ($val -match '(\d+\.?\d*)\s*(GB)') { return [math]::Round([double]$Matches[1] * 1024, 2) }
    if ($val -match '(\d+\.?\d*)\s*(MB)') { return [math]::Round([double]$Matches[1], 2) }
    if ($val -match '(\d+\.?\d*)\s*(kB|KB)') { return [math]::Round([double]$Matches[1] / 1024, 4) }
    if ($val -match '(\d+\.?\d*)\s*B')  { return [math]::Round([double]$Matches[1] / 1048576, 6) }
    return "0"
}

# ── Docker stats sampler ──────────────────────────────────────────────────────

Set-Content -Path $dockerCsv -Value "timestamp,container,cpu_pct,mem_usage_mib,mem_limit_mib,mem_pct,net_rx_mb,net_tx_mb"

function Sample-DockerStats {
    param([string]$ts)
    foreach ($c in $CONTAINERS) {
        $raw = docker stats $c --no-stream --format "{{.CPUPerc}}`t{{.MemUsage}}`t{{.MemPerc}}`t{{.NetIO}}" 2>$null
        if (-not $raw) { continue }

        $parts = $raw -split "`t"
        if ($parts.Count -lt 4) { continue }

        $cpu     = $parts[0].Trim().TrimEnd('%')
        $memSplit = ($parts[1] -split '/') | ForEach-Object { $_.Trim() }
        $memUsed  = ConvertTo-Mib $memSplit[0]
        $memLimit = if ($memSplit.Count -gt 1) { ConvertTo-Mib $memSplit[1] } else { "0" }
        $memPct   = $parts[2].Trim().TrimEnd('%')
        $netSplit = ($parts[3] -split '/') | ForEach-Object { $_.Trim() }
        $netRx    = ConvertTo-Mb $netSplit[0]
        $netTx    = if ($netSplit.Count -gt 1) { ConvertTo-Mb $netSplit[1] } else { "0" }

        Add-Content -Path $dockerCsv -Value "$ts,$c,$cpu,$memUsed,$memLimit,$memPct,$netRx,$netTx"
    }
}

# ── PostgreSQL connections sampler ────────────────────────────────────────────

Set-Content -Path $pgCsv -Value "timestamp,active_connections,idle_connections,total_connections,max_connections"

function Sample-PgConnections {
    param([string]$ts)
    $query = "SELECT COUNT(*) FILTER (WHERE state='active'), COUNT(*) FILTER (WHERE state='idle'), COUNT(*), current_setting('max_connections')::int FROM pg_stat_activity WHERE datname IS NOT NULL;"
    $result = docker exec -e "PGPASSWORD=$PG_PASSWORD" chatbot-db psql -U $PG_USER -d $PG_DB -t -A -F"," -c $query 2>$null
    if ($result) {
        # Ambil baris pertama yang berawalan digit (skip notice psql)
        $row = ($result -split "`n" | Where-Object { $_ -match '^\d' } | Select-Object -First 1)
        if ($row) {
            Add-Content -Path $pgCsv -Value "$ts,$($row.Trim())"
        }
    }
}

# ── Main loop ─────────────────────────────────────────────────────────────────

try {
    while ($true) {
        $ts = Get-Date -Format "yyyy-MM-ddTHH:mm:ss"
        Sample-DockerStats -ts $ts
        Sample-PgConnections -ts $ts
        Write-Host "[$ts] sampled" -ForegroundColor DarkGray
        Start-Sleep -Seconds $IntervalSeconds
    }
}
finally {
    Write-Host ""
    Write-Host "Selesai. Output:" -ForegroundColor Green
    Write-Host "  $dockerCsv"
    Write-Host "  $pgCsv"
}
