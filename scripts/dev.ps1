# Локальные команды для Windows без make. Запуск: .\scripts\dev.ps1 test

param(
    [Parameter(Position = 0)]
    [ValidateSet('install', 'lint', 'format', 'test', 'test-unit', 'test-integration',
                 'test-eval', 'cov', 'run', 'build', 'db-migrate', 'db-migrate-fresh',
                 'db-migrate-lint', 'db-seed-demo', 'db-seed-test', 'db-reset', 'ci',
                 'llm-check', 'tasks', 'gate', 'hooks', 'help')]
    [string]$Task = 'help'
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$Python = Join-Path $Root '.venv\Scripts\python.exe'
if (-not (Test-Path $Python)) { $Python = 'python' }

function Invoke-Step([string]$Label, [scriptblock]$Block) {
    Write-Host "==> $Label" -ForegroundColor Cyan
    & $Block
    if ($LASTEXITCODE -ne 0) { throw "step failed: $Label" }
}

switch ($Task) {
    'help' {
        Write-Host "scripts/dev.ps1 <task>`n"
        Write-Host "  install | lint | format | test | test-unit | test-integration | test-eval"
        Write-Host "  run | build | db-migrate | db-migrate-fresh | db-migrate-lint"
        Write-Host "  db-seed-demo | db-seed-test | db-reset | ci"
        Write-Host "  llm-check | tasks | gate | hooks"
    }
    'install' {
        Invoke-Step 'venv' { python -m venv .venv }
        $py = Join-Path $Root '.venv\Scripts\python.exe'
        Invoke-Step 'pip upgrade' { & $py -m pip install -U pip }
        Invoke-Step 'install deps' { & $py -m pip install -e ".[dev]" }
    }
    'lint'          { Invoke-Step 'ruff' { & $Python -m ruff check app tests scripts } }
    'format'        { Invoke-Step 'ruff format' { & $Python -m ruff format app tests scripts } }
    'test'          { Invoke-Step 'pytest' { & $Python -m pytest } }
    'test-unit'     { Invoke-Step 'pytest unit' { & $Python -m pytest tests/unit -m 'not eval' } }
    'test-integration' { Invoke-Step 'pytest integration' { & $Python -m pytest tests/integration } }
    'test-eval'     { Invoke-Step 'pytest eval' { & $Python -m pytest tests/eval -m eval } }
    'cov'           { Invoke-Step 'coverage' { & $Python -m pytest --cov --cov-report=term-missing } }
    'run'           { Invoke-Step 'uvicorn' { & $Python -m uvicorn app.main:app --reload --port 8000 } }
    'build'         { Invoke-Step 'import app' { & $Python -c "from app.main import app; print(app.title, len(app.routes), 'routes')" } }
    'db-migrate'    { Invoke-Step 'alembic upgrade' { & $Python -m alembic upgrade head } }
    'db-migrate-fresh' {
        Invoke-Step 'guard fresh' { & $Python scripts/db/guard.py fresh }
        Invoke-Step 'alembic upgrade' { & $Python -m alembic upgrade head }
    }
    'db-migrate-lint' { Invoke-Step 'migration lint' { & $Python scripts/ci/migration_lint.py } }
    'db-seed-demo'  { Invoke-Step 'seed demo' { & $Python -m scripts.seed } }
    'db-seed-test'  { Invoke-Step 'seed test' { & $Python -m scripts.seed_test } }
    'db-reset' {
        Invoke-Step 'guard reset' { & $Python scripts/db/guard.py reset }
        Invoke-Step 'alembic upgrade' { & $Python -m alembic upgrade head }
        Invoke-Step 'seed demo' { & $Python -m scripts.seed }
    }
    'ci' {
        Invoke-Step 'lint' { & $Python -m ruff check app tests scripts }
        Invoke-Step 'tests' { & $Python -m pytest }
        Invoke-Step 'build' { & $Python -c "from app.main import app; print(app.title)" }
    }
    'llm-check' {
        Invoke-Step 'gateway' {
            & $Python -c @"
from app.core.config import get_settings
from app.llm.openai_compatible import OpenAICompatibleProvider
s = get_settings()
p = OpenAICompatibleProvider(s.llm_base_url, s.llm_api_key, s.llm_model, s.llm_timeout)
print('base_url:', s.llm_base_url)
print('models:', p.list_models())
"@
        }
    }
    'tasks'   { Invoke-Step 'tasks index' { & $Python scripts/ci/tasks_index.py } }
    'gate'    { Invoke-Step 'branch guard' { & $Python scripts/ci/guard.py } }
    'hooks'   { Invoke-Step 'git hooks' { cmd /c "scripts\git\install-hooks.cmd" } }
}
