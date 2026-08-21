param(
  [Parameter(Position = 0)]
  [string]$Command
)

$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

function Invoke-Compose {
  & docker compose -f docker-compose.yml --project-name cityfix @args
}

function Ensure-Env {
  if (-not (Test-Path ".env")) {
    Write-Host "No .env found. Copying .env.example..."
    Copy-Item ".env.example" ".env"
  }
}

function Import-DotEnv {
  # Mirrors `set -a; source .env; set +a` — exports every KEY=VALUE line in
  # .env into the process environment so later steps (e.g. pg_isready) can
  # read POSTGRES_USER/POSTGRES_DB the same way the bash script does.
  foreach ($line in Get-Content ".env") {
    $trimmed = $line.Trim()
    if ($trimmed -eq "" -or $trimmed.StartsWith("#")) { continue }
    $parts = $trimmed.Split("=", 2)
    if ($parts.Count -ne 2) { continue }
    [Environment]::SetEnvironmentVariable($parts[0].Trim(), $parts[1].Trim(), "Process")
  }
}

function Wait-ForPostgres {
  Write-Host "Waiting for PostgreSQL to become healthy..."
  $pgUser = if ($env:POSTGRES_USER) { $env:POSTGRES_USER } else { "liftuj" }
  $pgDb = if ($env:POSTGRES_DB) { $env:POSTGRES_DB } else { "liftuj" }
  $retries = 40
  while ($true) {
    Invoke-Compose exec -T postgres pg_isready -U $pgUser -d $pgDb *> $null
    if ($LASTEXITCODE -eq 0) { break }
    $retries--
    if ($retries -le 0) {
      Write-Host "PostgreSQL did not become ready in time." -ForegroundColor Red
      exit 1
    }
    Start-Sleep -Seconds 2
  }
  Write-Host "PostgreSQL is healthy."
}

function Invoke-Up {
  Ensure-Env
  Import-DotEnv

  Write-Host "Building and starting Liftuj services..."
  Invoke-Compose build
  if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

  Invoke-Compose up -d postgres
  if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
  Wait-ForPostgres

  Write-Host "Running database migrations..."
  Invoke-Compose run --rm --no-deps api alembic upgrade head
  if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

  Write-Host "Seeding development data if needed..."
  Invoke-Compose run --rm --no-deps api python -m app.database.seed
  if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

  Write-Host "Starting API, portal, and backoffice..."
  Invoke-Compose up -d api portal backoffice
  if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

  if ($env:TELEGRAM_BOT_TOKEN) {
    Write-Host "Starting the Telegram bot..."
    Invoke-Compose up -d bot
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
  } else {
    Write-Host "TELEGRAM_BOT_TOKEN is not set - skipping the Telegram bot. Set it in .env and run"
    Write-Host "'docker compose up -d bot' (or re-run this script) once you have one from @BotFather."
  }

  Write-Host ""
  Write-Host "Liftuj is starting."
  Write-Host "  Portal:     http://localhost:3000"
  Write-Host "  Backoffice: http://localhost:3001"
  Write-Host "  API:        http://localhost:8000"
  Write-Host "  API docs:   http://localhost:8000/docs"
}

function Invoke-Down {
  Write-Host "Stopping Liftuj services (PostgreSQL data is preserved)..."
  Invoke-Compose stop
  Invoke-Compose rm -f
  Write-Host "Stopped. Volume cityfix_pgdata was left intact."
}

function Invoke-Clean {
  Write-Host "This will stop Liftuj, remove containers, networks, volumes, and local build artifacts."
  $confirm = Read-Host "Type 'yes' to continue"
  if ($confirm -ne "yes") {
    Write-Host "Aborted."
    return
  }
  Invoke-Compose down -v --remove-orphans --rmi local
  & docker volume rm cityfix_pgdata cityfix_uploads *> $null
  Remove-Item -Recurse -Force -ErrorAction SilentlyContinue -Path `
    "apps/portal/.next", "apps/backoffice/.next", "apps/api/.pytest_cache", "apps/api/.ruff_cache"
  Write-Host "Liftuj Docker environment has been reset."
}

function Usage {
  Write-Host "Usage: .\scripts\docker.ps1 {up|down|clean}"
  exit 1
}

switch ($Command) {
  "up" { Invoke-Up }
  "down" { Invoke-Down }
  "clean" { Invoke-Clean }
  default { Usage }
}
