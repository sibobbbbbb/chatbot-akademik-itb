param(
    [Parameter(Position=0)]
    [string]$Task = "help",

    [Parameter(Position=1)]
    [string]$Arg1 = ""
)

# SETUP
$ScriptDir = $PSScriptRoot
$ProjectRoot = Split-Path -Parent $ScriptDir
Set-Location $ProjectRoot

Write-Host "📂 Working Directory set to: $ProjectRoot" -ForegroundColor DarkGray

# COLORS
$ColorCyan = "Cyan"
$ColorGreen = "Green"
$ColorYellow = "Yellow"
$ColorRed = "Red"
$ColorWhite = "White"

function Print-Header {
    param([string]$Message)
    Write-Host "`n🚀 $Message" -ForegroundColor $ColorCyan
}

function Print-Success {
    param([string]$Message)
    Write-Host "✅ $Message" -ForegroundColor $ColorGreen
}

function Print-Error {
    param([string]$Message)
    Write-Host "❌ $Message" -ForegroundColor $ColorRed
}

# MAIN LOGIC
switch ($Task) {
    
    # DOCKER CONTROLS
    "up" {
        Print-Header "Starting Docker Compose..."
        docker compose up -d
        if ($LASTEXITCODE -eq 0) {
            Print-Success "System is running!"
            Write-Host "   📄 API Docs: http://localhost:8000/docs" -ForegroundColor $ColorWhite
            Write-Host "   🔗 Frontend: http://localhost:5273" -ForegroundColor $ColorWhite
            Write-Host "   🐘 Database: localhost:5432" -ForegroundColor $ColorWhite
        }
    }

    "down" {
        Print-Header "Stopping Services..."
        docker compose down
        Print-Success "Services stopped."
    }

    "restart" {
        Print-Header "Restarting Services..."
        docker compose restart
        Print-Success "Services restarted."
    }

    "rebuild" {
        Print-Header "Rebuilding Services..."
        docker compose up -d --build
        Print-Success "Rebuild complete."
    }

    "rebuild-be" {
        Print-Header "Rebuilding Backend Image..."
        docker compose up -d --build backend
        Print-Success "Rebuild complete."
    }

    "rebuild-fe" {
        Print-Header "Rebuilding Frontend Image..."
        docker compose up -d --build frontend
        Print-Success "Rebuild complete."
    }

    "logs-be" {
        Print-Header "Tailing Backend Logs (Ctrl+C to exit)..."
        docker compose logs -f backend
    }

    "logs-fe" {
        Print-Header "Tailing Frontend Logs (Ctrl+C to exit)..."
        docker compose logs -f frontend
    }

    # MIGRATIONS
    "migrate" {
        if ([string]::IsNullOrEmpty($Arg1)) {
            Print-Error "Missing migration message!"
            Write-Host "   Usage: .\scripts\dev.ps1 migrate `"Add new table`"" -ForegroundColor $ColorYellow
            return
        }

        Print-Header "1. Generating Migration File..."
        docker compose exec backend alembic revision --autogenerate -m "$Arg1"
        
        if ($LASTEXITCODE -ne 0) {
            Print-Error "Failed to generate migration. Aborting."
            return
        }
        
        Print-Success "Migration file created."

        Print-Header "2. Applying Changes to Database..."
        docker compose exec backend alembic upgrade head

        if ($LASTEXITCODE -eq 0) {
            Print-Success "Database migrated successfully!"
        } else {
            Print-Error "Failed to apply migration to database."
        }
    }

    "reset-db" {
        Print-Header "WARNING: RESETTING DATABASE (ALL DATA WILL BE LOST)"
        Write-Host "   Waiting 3 seconds... (Ctrl+C to cancel)" -ForegroundColor $ColorRed
        Start-Sleep -Seconds 3

        Write-Host "1. Destroying Containers & Volumes..." -ForegroundColor $ColorYellow
        docker compose down -v
        if ($LASTEXITCODE -ne 0) {
            Print-Error "Failed to destroy containers/volumes. Aborting reset-db."
            return
        }

        Write-Host "2. Starting Fresh Containers..." -ForegroundColor $ColorYellow
        docker compose up -d --build
        if ($LASTEXITCODE -ne 0) {
            Print-Error "Failed to start fresh containers. Aborting reset-db."
            return
        }

        Write-Host "3. Cleaning ChromaDB & BM25 index..." -ForegroundColor $ColorYellow
        docker compose exec ai-engine python3 -c @"
import shutil, os
if os.path.exists('/app/chroma_db'):
    shutil.rmtree('/app/chroma_db')
    print('  ChromaDB directory deleted')
for f in ['/app/indices/bm25_index.pkl', '/app/indices/bm25_metadata.pkl']:
    if os.path.exists(f):
        os.remove(f)
        print(f'  Deleted {f}')
print('  Done.')
"@
        if ($LASTEXITCODE -ne 0) {
            Print-Error "Failed to clean ChromaDB/BM25. Aborting reset-db."
            return
        }
        docker compose restart ai-engine

        Write-Host "4. Waiting for DB to be ready..." -ForegroundColor $ColorYellow
        Start-Sleep -Seconds 5

        Write-Host "5. Applying Migrations..." -ForegroundColor $ColorYellow
        docker compose exec backend alembic upgrade head
        if ($LASTEXITCODE -ne 0) {
            Print-Error "Failed to apply migrations during reset-db."
            return
        }

        Print-Success "Database has been reset and migrated fresh!"
    }

    # --- UTILITIES ---
    "shell" {
        switch ($Arg1) {
            "db" { 
                Print-Header "Entering Postgres Shell..."
                docker compose exec db psql -U admin -d chatbotdb 
            }
            "backend" { 
                Print-Header "Entering Backend Container Shell..."
                docker compose exec backend bash 
            }
            Default { 
                Print-Error "Unknown target. Usage: .\scripts\dev.ps1 shell [backend|db]" 
            }
        }
    }

    # --- HELP ---
    "help" {
        Write-Host "==========================================" -ForegroundColor $ColorCyan
        Write-Host "🤖 DEV HELPER CLI" -ForegroundColor $ColorCyan
        Write-Host "==========================================" -ForegroundColor $ColorCyan
        Write-Host "RUN FROM ROOT: .\scripts\dev.ps1 <command>" -ForegroundColor $ColorWhite
        Write-Host ""
        Write-Host "Docker Controls:" -ForegroundColor $ColorYellow
        Write-Host "  up              - Start Docker Compose services"
        Write-Host "  down            - Stop services"
        Write-Host "  restart         - Restart services"
        Write-Host "  rebuild         - Rebuild all services"
        Write-Host "  rebuild-be      - Rebuild backend only"
        Write-Host "  rebuild-fe      - Rebuild frontend only"
        Write-Host ""
        Write-Host "Logs:" -ForegroundColor $ColorYellow
        Write-Host "  logs-be         - Tail backend logs"
        Write-Host "  logs-fe         - Tail frontend logs"
        Write-Host ""
        Write-Host "Database:" -ForegroundColor $ColorYellow
        Write-Host "  migrate `"msg`"  - Create & apply Alembic migration"
        Write-Host "  reset-db        - Full database reset (drop, recreate, migrate)"
        Write-Host ""
        Write-Host "Utilities:" -ForegroundColor $ColorYellow
        Write-Host "  shell backend   - Enter backend container shell"
        Write-Host "  shell db        - Enter PostgreSQL shell"
        Write-Host ""
    }

    Default {
        Print-Error "Unknown command '$Task'"
        Write-Host "Run '.\scripts\dev.ps1 help' to see available commands." -ForegroundColor $ColorYellow
    }
}