$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Py = Join-Path $Root ".venv\Scripts\python.exe"

if (-not (Test-Path $Py)) {
  Write-Host "Creating Python virtual environment..."
  python -m venv (Join-Path $Root ".venv")
  & $Py -m pip install --upgrade pip
  & $Py -m pip install -r (Join-Path $Root "backend\requirements.txt")
}

# Build frontend if dist is missing
$Dist = Join-Path $Root "frontend\dist\index.html"
if (-not (Test-Path $Dist)) {
  Push-Location (Join-Path $Root "frontend")
  npm install
  npm run build
  Pop-Location
}

# Use Electron if installed, otherwise launch backend + frameless Edge/Chrome app window
$ElectronExe = Join-Path $Root "desktop\node_modules\.bin\electron.cmd"
if (Test-Path $ElectronExe) {
  Push-Location (Join-Path $Root "desktop")
  & $ElectronExe .
  Pop-Location
  exit 0
}

# Keep a predictable local API port so the hosted frontend can reach this PC.
$Port = 8765
$ExistingListener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
$Proc = $null
$ReuseBackend = $false

if ($ExistingListener) {
  try {
    $health = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/api/system/health" -TimeoutSec 2
    if ($health.status -eq "ok") {
      $ReuseBackend = $true
      Write-Host "Reusing MUVORN STUDIO backend already running on port $Port."
    }
  } catch {
    throw "Port $Port is already occupied by another process. Close that process, then launch MUVORN STUDIO again."
  }
}

$env:MUVORN_PORT = "$Port"
$env:MUVORN_HOST = "127.0.0.1"
if (-not $ReuseBackend) {
  Write-Host "Starting MUVORN STUDIO backend on http://127.0.0.1:$Port ..."
  $Proc = Start-Process -FilePath $Py -ArgumentList "-m", "backend.main" -WorkingDirectory $Root -WindowStyle Hidden -PassThru
}

$Url = "http://127.0.0.1:$Port"
for ($i = 0; $i -lt 30; $i++) {
  try {
    $resp = Invoke-RestMethod -Uri "$Url/api/system/health" -TimeoutSec 1
    if ($resp.status -eq "ok") { break }
  } catch {
    Start-Sleep -Milliseconds 350
  }
}

$Edge = "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe"
if (-not (Test-Path $Edge)) { $Edge = "${env:ProgramFiles}\Microsoft\Edge\Application\msedge.exe" }
if (Test-Path $Edge) {
  $ProfileDir = Join-Path $Root ".desktop-profile"
  New-Item -ItemType Directory -Force -Path $ProfileDir | Out-Null
  Write-Host "Opening MUVORN STUDIO Desktop Window at $Url ..."
  Start-Process -FilePath $Edge -ArgumentList "--app=$Url", "--user-data-dir=$ProfileDir", "--window-size=1440,900", "--no-first-run" -Wait
  if ($Proc) { try { Stop-Process -Id $Proc.Id -Force -ErrorAction SilentlyContinue } catch {} }
} else {
  Start-Process $Url
  Write-Host "MUVORN STUDIO running at $Url (Press Enter to stop server)"
  Read-Host | Out-Null
  if ($Proc) { try { Stop-Process -Id $Proc.Id -Force -ErrorAction SilentlyContinue } catch {} }
}
