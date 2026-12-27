$ErrorActionPreference = "Stop"
ruff check .
if ($LASTEXITCODE -ne 0) { exit 1 }
ruff format --check .
if ($LASTEXITCODE -ne 0) { exit 1 }
pytest
if ($LASTEXITCODE -ne 0) { exit 1 }
if (Test-Path data\calibration\files.csv) {
    python scripts\check_split.py data
    if ($LASTEXITCODE -ne 0) { exit 1 }
}
Write-Host "CHECK PASSED"
