#Requires -Version 7
param(
  [ValidateSet("FromSnapshot","Fresh")] [string]$Mode = "FromSnapshot",
  [string]$Scenario = "World",
  [int]$Population = 50,
  [string]$Seed = "auto",
  [switch]$Canonical,
  [switch]$QuietPip
)

$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $true

# --- Root & venv ---
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root
Write-Host ">>> FREELINGS loader starting in $root"

if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
  $candidates = @(
    "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe",
    "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
    "py -3",
    "python",
    "python3"
  )
  $pyExe = $candidates |
    Where-Object { ($_ -like '*python.exe' -and (Test-Path $_)) -or (Get-Command $_ -ErrorAction SilentlyContinue) } |
    Select-Object -First 1
  if (-not $pyExe) { throw "Python 3.x not found." }
  $pyCmd = ($pyExe -match 'python\.exe$') ? "`"$pyExe`"" : $pyExe
  iex "$pyCmd -m venv .venv"
}

$venvPy = ".\.venv\Scripts\python.exe"
$env:PYTHONUNBUFFERED            = "1"
$env:PIP_DISABLE_PIP_VERSION_CHECK = "1"
$env:PIP_NO_PYTHON_WARNINGS      = "1"

# --- Deps (quiet & idempotent) ---
& $venvPy -m pip install $(if($QuietPip){'-q'}) --upgrade pip

if (Test-Path ".\requirements.txt") {
  $hashPath = ".\.venv\.requirements.sha256"
  $newHash  = (Get-FileHash .\requirements.txt -Algorithm SHA256).Hash
  $oldHash  = (Get-Content $hashPath -ErrorAction SilentlyContinue) ?? ''
  if ($newHash -ne $oldHash) {
    & $venvPy -m pip install $(if($QuietPip){'-q'}) -r .\requirements.txt
    Set-Content $hashPath $newHash
  }
} else {
  $site = Join-Path $PWD ".venv\Lib\site-packages"
  if (-not (Test-Path (Join-Path $site "google\cloud\storage"))) {
    & $venvPy -m pip install $(if($QuietPip){'-q'}) google-cloud-storage
  }
}

# --- Build args ---
$argList = @('-u', '.\tools\load_system.py', '--mode', $Mode)

if ($Mode -eq 'Fresh') {
  $argList += @('--scenario', $Scenario, '--population', $Population, '--seed', $Seed)
}

# Python expects a VALUE for --canonical
$canonVal = $Canonical.IsPresent ? 'true' : 'false'
$argList += @('--canonical', $canonVal)

# --- Run & tee logs ---
$log = Join-Path $env:TEMP 'freelings_last_run.log'
Remove-Item $log -ErrorAction SilentlyContinue
Write-Host ">>> Launching: $venvPy $($argList -join ' ')"
& $venvPy @argList 2>&1 | Tee-Object -FilePath $log | ForEach-Object { $_ }
$code = $LASTEXITCODE

# --- Summary (robust, PS7) ---
try {
  $manifestPath = Join-Path (Get-Location) 'manifest.json'
  if (Test-Path $manifestPath) {
    $m = Get-Content $manifestPath -Raw | ConvertFrom-Json
    $snap = $m.last_snapshot ??
            ((Get-ChildItem .\snapshots\*.json -ErrorAction SilentlyContinue |
               Sort-Object LastWriteTime -Desc | Select-Object -First 1).FullName ?? '(none)')
    Write-Host ">>> Summary:"
    Write-Host ("    Mode:        {0}" -f ($m.mode ?? $Mode))
    Write-Host ("    Scenario:    {0}" -f ($m.scenario ?? $Scenario))
    Write-Host ("    Population:  {0}" -f ($m.population ?? $Population))
    Write-Host ("    Canonical:   {0}" -f ($m.canonical ?? $Canonical.IsPresent))
    Write-Host ("    Snapshot:    {0}" -f $snap)
    Write-Host ("    Log:         {0}" -f $log)
  } else {
    Write-Host ">>> Summary: manifest.json not found."
    Write-Host ("    Log:         {0}" -f $log)
  }
} catch {
  Write-Warning "Summary failed: $($_.Exception.Message)"
  Write-Host ("    Log:         {0}" -f $log)
}

Write-Host ">>> Exit code: $code"
exit $code
