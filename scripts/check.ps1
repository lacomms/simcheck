$ErrorActionPreference = "Stop"
ruff check .
if ($LASTEXITCODE -ne 0) { exit 1 }
ruff format --check .
if ($LASTEXITCODE -ne 0) { exit 1 }
pytest
if ($LASTEXITCODE -ne 0) { exit 1 }
Write-Host "CHECK PASSED"
