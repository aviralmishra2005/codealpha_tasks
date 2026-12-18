$ProjectRoot = Split-Path -Parent $PSScriptRoot
$ServerLauncher = Join-Path $PSScriptRoot "start_server.ps1"
$AppLauncher = Join-Path $PSScriptRoot "start_app.ps1"

Write-Host "Starting LibreTranslate server in a separate window..."
Start-Process powershell -WorkingDirectory $ProjectRoot -ArgumentList @(
    "-NoExit",
    "-ExecutionPolicy", "Bypass",
    "-File", $ServerLauncher
)

Write-Host "Starting Streamlit UI in a separate window..."
Start-Process powershell -WorkingDirectory $ProjectRoot -ArgumentList @(
    "-NoExit",
    "-ExecutionPolicy", "Bypass",
    "-File", $AppLauncher
)
