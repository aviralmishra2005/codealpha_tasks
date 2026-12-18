param(
    [int]$Port = 8501,
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$ExtraArgs
)

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$PythonExe = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$AppScript = Join-Path $ProjectRoot "app.py"

if (-not (Test-Path $PythonExe)) {
    Write-Error "Virtual environment not found at $PythonExe. Create .venv and install requirements first."
    exit 1
}

Set-Location $ProjectRoot
& $PythonExe -m streamlit run $AppScript --server.port $Port @ExtraArgs
exit $LASTEXITCODE
