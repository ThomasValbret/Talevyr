[CmdletBinding()]
param(
    [int]$BackendPort = 8000,
    [int]$FrontendPort = 5000,
    [switch]$DryRun,
    [string]$LogPath
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$StateFile = Join-Path $ProjectRoot 'qa\runtime\launcher-state.json'

function Write-Step {
    param([string]$Message, [string]$Color = 'Cyan')
    Write-Host $Message -ForegroundColor $Color
    if ($LogPath) { Add-Content -Path $LogPath -Value $Message }
}

function Initialize-LogFile {
    param([string]$RequestedPath, [string]$Header)
    if (-not $RequestedPath) { return $null }
    $resolvedPath = if ([System.IO.Path]::IsPathRooted($RequestedPath)) { $RequestedPath } else { Join-Path $ProjectRoot $RequestedPath }
    $parent = Split-Path -Parent $resolvedPath
    if ($parent) { New-Item -ItemType Directory -Force -Path $parent | Out-Null }
    Set-Content -Path $resolvedPath -Value $Header
    return $resolvedPath
}

function Expand-DescendantProcessIds {
    param([uint32[]]$RootIds)
    $all = @(Get-CimInstance Win32_Process | Select-Object ProcessId, ParentProcessId)
    $queue = New-Object System.Collections.Generic.Queue[uint32]
    $seen = @{}
    foreach ($root in $RootIds) {
        if ($root -and -not $seen.ContainsKey($root)) {
            $seen[$root] = $true
            $queue.Enqueue([uint32]$root)
        }
    }
    while ($queue.Count -gt 0) {
        $current = $queue.Dequeue()
        foreach ($proc in $all) {
            if ($proc.ParentProcessId -eq $current -and -not $seen.ContainsKey([uint32]$proc.ProcessId)) {
                $seen[[uint32]$proc.ProcessId] = $true
                $queue.Enqueue([uint32]$proc.ProcessId)
            }
        }
    }
    return @($seen.Keys | ForEach-Object { [uint32]$_ })
}

function Get-ProtectedAncestorProcessIds {
    $protected = @{}
    $current = [uint32]$PID
    while ($current -and -not $protected.ContainsKey($current)) {
        $protected[$current] = $true
        $proc = Get-CimInstance Win32_Process -Filter "ProcessId = $current" -ErrorAction SilentlyContinue
        if (-not $proc -or -not $proc.ParentProcessId -or $proc.ParentProcessId -eq 0) { break }
        $current = [uint32]$proc.ParentProcessId
    }
    return $protected
}

function Get-LauncherState {
    if (-not (Test-Path $StateFile)) { return $null }
    try { return Get-Content $StateFile -Raw | ConvertFrom-Json } catch { return $null }
}

function Add-CandidatePid {
    param([uint32]$ProcId, [hashtable]$Protected, [hashtable]$Seen, [System.Collections.Generic.List[uint32]]$Roots)
    if ($ProcId -and -not $Protected.ContainsKey($ProcId) -and -not $Seen.ContainsKey($ProcId)) {
        $Seen[$ProcId] = $true
        $Roots.Add($ProcId)
    }
}

$LogPath = Initialize-LogFile -RequestedPath $LogPath -Header "LangSuite stop log $(Get-Date -Format s)"
Write-Step 'Stopping obvious local LangSuite processes...'
$protected = Get-ProtectedAncestorProcessIds
$seen = @{}
$roots = New-Object 'System.Collections.Generic.List[uint32]'
$state = Get-LauncherState
if ($state) {
    if ($state.backendPid) { Add-CandidatePid -ProcId ([uint32]$state.backendPid) -Protected $protected -Seen $seen -Roots $roots }
    if ($state.frontendPid) { Add-CandidatePid -ProcId ([uint32]$state.frontendPid) -Protected $protected -Seen $seen -Roots $roots }
    if ($state.backendPort) { $BackendPort = [int]$state.backendPort }
    if ($state.frontendPort) { $FrontendPort = [int]$state.frontendPort }
}
foreach ($port in @($BackendPort, $FrontendPort)) {
    if ($port -le 0) { continue }
    try {
        $owners = Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique
        foreach ($owner in $owners) { Add-CandidatePid -ProcId ([uint32]$owner) -Protected $protected -Seen $seen -Roots $roots }
    } catch {}
}
$escaped = [Regex]::Escape($ProjectRoot)
$candidates = @(Get-CimInstance Win32_Process | Where-Object {
    ($_.CommandLine -match $escaped) -and (
        $_.CommandLine -match 'uvicorn' -or
        $_.CommandLine -match 'vite' -or
        $_.CommandLine -match 'node(.exe)? .*vite' -or
        $_.CommandLine -match 'npm(.cmd)? run dev' -or
        $_.CommandLine -match 'npm(.cmd)? run preview'
    )
})
foreach ($proc in $candidates) { Add-CandidatePid -ProcId ([uint32]$proc.ProcessId) -Protected $protected -Seen $seen -Roots $roots }
if ($roots.Count -eq 0) {
    Write-Step 'No obvious LangSuite backend/frontend processes were found.' 'Yellow'
    if ($DryRun) { Write-Step 'Dry-run mode only described the stop plan.' 'Yellow' }
    return
}
foreach ($procId in (Expand-DescendantProcessIds -RootIds $roots.ToArray() | Sort-Object -Descending)) {
    if ($protected.ContainsKey([uint32]$procId)) { continue }
    try {
        if ($DryRun) { Write-Step "[dry-run] Would stop process $procId" 'Yellow' }
        else { Stop-Process -Id $procId -Force -ErrorAction Stop; Write-Step "Stopped process $procId" 'Green' }
    } catch { Write-Warning "Failed to stop process $procId: $_" }
}
if (-not $DryRun -and (Test-Path $StateFile)) { Remove-Item $StateFile -Force -ErrorAction SilentlyContinue }
if ($DryRun) { Write-Step 'Dry-run mode only described the stop plan.' 'Yellow' }
