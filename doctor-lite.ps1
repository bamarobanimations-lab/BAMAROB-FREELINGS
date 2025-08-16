<#  doctor.ps1  —  repo health check for FREELINGS (PowerShell 7)
    Safe, no-exit diagnostics with [GO] / [WARN] / [NO-GO] messages.
#>

[CmdletBinding()]
param(
  [switch]$Log,
  [switch]$RunPrecommit,
  [switch]$RunTests
)

# ============= Helpers =============
$script:GoCount   = 0
$script:WarnCount = 0
$script:NoGoCount = 0

function Go   ($m) { $script:GoCount++;   Write-Host "[GO]   $m" -ForegroundColor Green }
function Warn ($m) { $script:WarnCount++; Write-Host "[WARN] $m" -ForegroundColor Yellow }
function NoGo ($m) { $script:NoGoCount++; Write-Host "[NO-GO] $m" -ForegroundColor Red }

function Step([string]$name, [scriptblock]$block) {
  Write-Host "`n=== $name ===" -ForegroundColor Cyan
  try { & $block } catch { NoGo "$name failed: $($_.Exception.Message)" }
}

function Resolve-Python {
  param([string]$Root)
  $venvPy = Join-Path $Root ".venv\Scripts\python.exe"
  if (Test-Path $venvPy) { return $venvPy }
  try {
    $p = (Get-Command python -ErrorAction Stop).Source
    return $p
  } catch { return $null }
}

function Exec-Cmd {
  param([string]$Exe, [string[]]$Args)
  $ok = $false
  try {
    $proc = Start-Process -FilePath $Exe -ArgumentList $Args -NoNewWindow -PassThru -Wait -RedirectStandardOutput "$env:TEMP\_doc_out.txt" -RedirectStandardError "$env:TEMP\_doc_err.txt"
    $out = (Get-Content "$env:TEMP\_doc_out.txt" -ErrorAction SilentlyContinue) -join [Environment]::NewLine
    $err = (Get-Content "$env:TEMP\_doc_err.txt" -ErrorAction SilentlyContinue) -join [Environment]::NewLine
    if ($proc.ExitCode -eq 0) { $ok = $true }
    return [pscustomobject]@{ Ok=$ok; Code=$proc.ExitCode; StdOut=$out; StdErr=$err }
  } catch {
    return [pscustomobject]@{ Ok=$false; Code=-1; StdOut=""; StdErr=$_.Exception.Message }
  } finally {
    Remove-Item "$env:TEMP\_doc_out.txt","$env:TEMP\_doc_err.txt" -ErrorAction SilentlyContinue
  }
}

# Start transcript if asked
if ($Log) {
  try {
    $ts = Get-Date -Format "yyyyMMdd_HHmmss"
    $logPath = Join-Path (Get-Location) "doctor_$ts.log"
    Start-Transcript -Path $logPath -Append | Out-Null
    Warn "Transcript -> $logPath (info/warn only; no secrets)."
  } catch { Warn "Could not start transcript: $($_.Exception.Message)" }
}

$root = (Get-Location).Path
$py   = Resolve-Python -Root $root

# ============= Steps =============

Step "Environment" {
  Write-Host ("Root: {0}" -f $root)
  Write-Host ("OS  : {0}" -f ([System.Environment]::OSVersion.VersionString))
  Write-Host ("PS  : {0}" -f $PSVersionTable.PSVersion)
  if ($root -match '\\Desktop\\' -or $root -match 'OneDrive') {
    Warn "Repo is under Desktop/OneDrive. Windows Controlled Folder Access can block writes. Prefer C:\dev\freelings."
  } else {
    Go "Repo location looks fine."
  }
}

Step "Structure: folders & key files" {
  $needDirs  = @("core","tools","tests")
  $needFiles = @("core\core_simulation.py","tools\load_system.py")
  $missing = @()

  foreach ($d in $needDirs)  { if (-not (Test-Path (Join-Path $root $d)))  { $missing += $d } }
  foreach ($f in $needFiles) { if (-not (Test-Path (Join-Path $root $f))) { $missing += $f } }

  if ($missing.Count -eq 0) { Go "All required items present." }
  else { NoGo ("Missing: {0}" -f ($missing -join ', ')) }
}

Step "Python / venv" {
  if ($py) {
    $v = Exec-Cmd -Exe $py -Args @("-V")
    if ($v.Ok) { Go "Python: $($v.StdOut.Trim()) ($py)" } else { Warn "Python found but failed to run: $($v.StdErr)" }
    $pip = Exec-Cmd -Exe $py -Args @("-m","pip","-V")
    if ($pip.Ok) { Go "pip: $($pip.StdOut.Trim())" } else { Warn "pip not working in this interpreter." }
  } else {
    NoGo "Python not found. Expected .venv\Scripts\python.exe or 'python' on PATH."
  }
}

Step "Permissions: read-only & 'blocked' files" {
  $ro = (Get-ChildItem -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.IsReadOnly }).Count
  if ($ro -gt 0) {
    Warn "$ro files are ReadOnly → fix: Get-ChildItem -Recurse -File | ForEach-Object { `$_.IsReadOnly = `$false }"
  } else { Go "No ReadOnly files." }

  $blocked = 0
  Get-ChildItem -Recurse -File -ErrorAction SilentlyContinue | ForEach-Object {
    try {
      $s = Get-Item -LiteralPath $_.FullName -Stream Zone.Identifier -ErrorAction Stop
      if ($s) { $blocked++ }
    } catch { }
  }
  if ($blocked -gt 0) {
    Warn "$blocked files are 'blocked' (Zone.Identifier) → fix: Get-ChildItem -Recurse -File | Unblock-File"
  } else { Go "No 'blocked' files." }
}

Step "Write sanity (Controlled Folder Access/AV check)" {
  $probe = Join-Path $root "core\__write_test__.txt"
  try {
    "ok" | Set-Content -Path $probe -Encoding UTF8 -Force
    Remove-Item $probe -Force
    Go "Can write inside repo."
  } catch {
    NoGo "Write blocked: $($_.Exception.Message)"
  }
}

Step "Python import smoke tests" {
  if (-not $py) { throw "No Python." }

  $snippet = @"
import sys
print("cwd:", sys.argv[1])
print("sys.path[0:3]:", sys.path[:3])
import core, tools
print("core ok:", getattr(core,"__file__",None))
print("tools ok:", getattr(tools,"__file__",None))
try:
    from core.core_simulation import SNAPSHOT_SCHEMA
    print("SNAPSHOT_SCHEMA import: OK")
except Exception as e:
    print("SNAPSHOT_SCHEMA import: FAIL,", e)
"@
  $tmp = Join-Path $env:TEMP "_doc_snip.py"
  $snippet | Set-Content -Path $tmp -Encoding UTF8 -Force
  $run = Exec-Cmd -Exe $py -Args @($tmp, $root)
  Remove-Item $tmp -Force -ErrorAction SilentlyContinue

  if ($run.Ok) {
    Go "Python imports succeeded."
    ($run.StdOut -split "`r?`n") | ForEach-Object { Write-Host "  $_" -ForegroundColor DarkGray }
  } else {
    NoGo "Python imports failed. $($run.StdErr)"
  }
}

# 6) Git & pre-commit (won't break the run)
try { $inGit = git rev-parse --is-inside-work-tree 2>$null } catch { $inGit = $null }

if ($inGit -ne 'true') {
    Warn 'Not a Git repo (or git not on PATH). pre-commit will not auto-run.'
}
elseif (Test-Path '.pre-commit-config.yaml') {
    try {
        & $py -m pre_commit run --all-files
        Info 'pre-commit executed (non-zero exit is okay if it fixed files).'
    }
    catch {
        Warn 'pre-commit failed to run (likely permissions / Controlled Folder Access).'
    }
}
