param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$ExtraArgs
)

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$PythonExe = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$ServerScript = Join-Path $ProjectRoot "run_translation_server.py"

if (-not (Test-Path $PythonExe)) {
    Write-Error "Virtual environment not found at $PythonExe. Create .venv and install requirements first."
    exit 1
}

Set-Location $ProjectRoot
& $PythonExe $ServerScript @ExtraArgs
exit $LASTEXITCODE
