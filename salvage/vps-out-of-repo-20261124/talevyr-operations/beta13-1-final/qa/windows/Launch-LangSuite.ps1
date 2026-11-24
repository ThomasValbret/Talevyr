[CmdletBinding()]
param(
    [int]$BackendPort = 8000,
    [int]$FrontendPort = 5000,
    [ValidateSet('jdr', 'editor')]
    [string]$SurfaceMode = 'jdr',
    [switch]$NoBrowser,
    [switch]$PreviewBuild,
    [switch]$DryRun,
    [string]$LogPath,
    [int]$WaitTimeoutSeconds = 90
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$ClientDir = Join-Path $ProjectRoot 'client'
$PythonExe = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
$StaticDist = Join-Path $ClientDir 'dist'
$MainPy = Join-Path $ProjectRoot 'main.py'
$PackageJsonPath = Join-Path $ClientDir 'package.json'
$RuntimeDir = Join-Path $ProjectRoot 'qa\runtime'
$StateFile = Join-Path $RuntimeDir 'launcher-state.json'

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
    if ($parent) {
        New-Item -ItemType Directory -Force -Path $parent | Out-Null
    }
    Set-Content -Path $resolvedPath -Value $Header
    return $resolvedPath
}

function Require-Path {
    param([string]$PathToCheck, [string]$Label)
    if (-not (Test-Path $PathToCheck)) {
        throw "$Label was not found at $PathToCheck"
    }
}

function Require-PathSoft {
    param([string]$PathToCheck, [string]$Label)
    if (Test-Path $PathToCheck) {
        return
    }
    if ($DryRun) {
        Write-Step "[dry-run] Missing $Label at $PathToCheck; install/setup is expected to create or restore it before a real launch." 'Yellow'
        return
    }
    throw "$Label was not found at $PathToCheck"
}

function Require-Command {
    param([string]$Name)
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "Required command '$Name' was not found in PATH."
    }
}

function Require-CommandSoft {
    param([string]$Name)
    if (Get-Command $Name -ErrorAction SilentlyContinue) {
        return
    }
    if ($DryRun) {
        Write-Step "[dry-run] Missing command '$Name'; a real launch would require it in PATH." 'Yellow'
        return
    }
    throw "Required command '$Name' was not found in PATH."
}

function Resolve-NpmLauncher {
    $npmCmd = Get-Command npm.cmd -ErrorAction SilentlyContinue
    if ($npmCmd) {
        return @{ FilePath = $npmCmd.Source; PrefixArgs = @() ; Display = 'npm.cmd' }
    }
    $npm = Get-Command npm -ErrorAction SilentlyContinue
    if ($npm) {
        $source = $npm.Source
        $extension = [System.IO.Path]::GetExtension($source)
        if ($extension -in @('.cmd', '.bat', '.exe')) {
            return @{ FilePath = $source; PrefixArgs = @() ; Display = $npm.Name }
        }
        return @{ FilePath = 'cmd.exe'; PrefixArgs = @('/d', '/c', $source) ; Display = $npm.Name }
    }
    throw "Required command 'npm' was not found in PATH."
}

function Test-PortAvailable {
    param([int]$Port)
    $listener = $null
    try {
        $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $Port)
        $listener.Start()
        return $true
    } catch {
        return $false
    } finally {
        if ($listener) { $listener.Stop() }
    }
}

function Wait-ForHttp {
    param([string]$Url, [string]$Label, [int]$TimeoutSeconds = 30)
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2
            if ($response.StatusCode -lt 500) {
                Write-Step "$Label ready at $Url" 'Green'
                return
            }
        } catch {
            Start-Sleep -Milliseconds 400
        }
    }
    throw "$Label did not become ready at $Url within $TimeoutSeconds seconds."
}

function Format-CommandForLog {
    param([string]$FilePath, [string[]]$Arguments)
    $parts = @($FilePath) + $Arguments
    return ($parts | ForEach-Object {
        if ($_ -match '\s') { '"' + ($_ -replace '"', '\"') + '"' } else { $_ }
    }) -join ' '
}

function Start-OrDescribeProcess {
    param([string]$Label, [string]$FilePath, [string[]]$Arguments, [string]$WorkingDirectory, [string]$WaitUrl, [string]$WaitLabel)
    Write-Step $Label
    $display = Format-CommandForLog -FilePath $FilePath -Arguments $Arguments
    if ($DryRun) {
        Write-Step ("[dry-run] Would run in {0}: {1}" -f $WorkingDirectory, $display) 'Yellow'
        return 0
    }
    $proc = Start-Process -FilePath $FilePath -ArgumentList $Arguments -WorkingDirectory $WorkingDirectory -PassThru
    Write-Step "Started PID $($proc.Id): $display" 'DarkGray'
    if ($WaitUrl) { Wait-ForHttp -Url $WaitUrl -Label $WaitLabel -TimeoutSeconds $WaitTimeoutSeconds }
    return [int]$proc.Id
}

function Write-StateFile {
    param([int]$BackendPid, [int]$FrontendPid, [string]$BrowserUrl)
    New-Item -ItemType Directory -Force -Path $RuntimeDir | Out-Null
    $payload = [ordered]@{
        surfaceMode = $SurfaceMode
        backendPort = $BackendPort
        frontendPort = $FrontendPort
        backendPid = if ($BackendPid -gt 0) { $BackendPid } else { $null }
        frontendPid = if ($FrontendPid -gt 0) { $FrontendPid } else { $null }
        browserUrl = $BrowserUrl
    }
    $payload | ConvertTo-Json | Set-Content -Path $StateFile -Encoding utf8
}

$LogPath = Initialize-LogFile -RequestedPath $LogPath -Header "LangSuite launch log $(Get-Date -Format s)"
if ($BackendPort -lt 1 -or $BackendPort -gt 65535 -or $FrontendPort -lt 1 -or $FrontendPort -gt 65535) { throw 'Ports must be between 1 and 65535.' }
if ($WaitTimeoutSeconds -lt 5 -or $WaitTimeoutSeconds -gt 180) { throw 'WaitTimeoutSeconds must be between 5 and 180.' }
Require-PathSoft $PythonExe 'Virtual environment python.exe'
Require-Path $MainPy 'Backend main.py'
$npmLauncher = $null
if ($SurfaceMode -eq 'editor') {
    Require-Path $PackageJsonPath 'Frontend package.json'
    Require-PathSoft (Join-Path $ClientDir 'node_modules') 'Frontend node_modules'
    Require-CommandSoft cmd.exe
    $npmLauncher = if ($DryRun) { @{ FilePath = 'npm.cmd'; PrefixArgs = @(); Display = 'npm.cmd' } } else { Resolve-NpmLauncher }
    if ($PreviewBuild) {
        Require-PathSoft $StaticDist 'Built frontend dist directory'
        Write-Step 'Editor launch mode uses the built dist output from the last successful install/build step.'
    } else {
        Write-Step 'Editor launch mode mirrors the classic QA path: backend + Vite dev server on the fixed frontend port.' 'Yellow'
    }
} else {
    Write-Step 'JDR branch launch mode is active: backend + hidden play shell on /play. Frontend dev server is not started in this mode.' 'Yellow'
}
if (-not $DryRun) {
    if (-not (Test-PortAvailable -Port $BackendPort)) { throw "Backend port $BackendPort is already in use. Choose another port or free it before launching." }
    if ($SurfaceMode -eq 'editor' -and -not (Test-PortAvailable -Port $FrontendPort)) { throw "Frontend port $FrontendPort is already in use. The launcher now uses --strictPort and will not silently drift to another port." }
}
$backendArgs = @('-m', 'uvicorn', 'main:app', '--host', '127.0.0.1', '--port', "$BackendPort")
$serverProfile = if ($SurfaceMode -eq 'jdr') { 'rpg' } else { 'workbench' }
$previousServerProfile = $env:TALEVYR_SERVER_PROFILE
$env:TALEVYR_SERVER_PROFILE = $serverProfile
$backendPid = Start-OrDescribeProcess -Label "Starting backend on http://127.0.0.1:$BackendPort" -FilePath $PythonExe -Arguments $backendArgs -WorkingDirectory $ProjectRoot -WaitUrl "http://127.0.0.1:$BackendPort/openapi.json" -WaitLabel 'Backend'
$env:TALEVYR_SERVER_PROFILE = $previousServerProfile
$frontendPid = 0
$browserUrl = "http://127.0.0.1:$BackendPort/play"
if ($SurfaceMode -eq 'editor') {
    $frontendArgs = if ($PreviewBuild) { $npmLauncher.PrefixArgs + @('run', 'preview', '--', '--host', '127.0.0.1', '--port', "$FrontendPort", '--strictPort') } else { $npmLauncher.PrefixArgs + @('run', 'dev', '--', '--host', '127.0.0.1', '--port', "$FrontendPort", '--strictPort') }
    $frontendPid = Start-OrDescribeProcess -Label "Starting frontend on http://127.0.0.1:$FrontendPort using $($npmLauncher.Display)" -FilePath $npmLauncher.FilePath -Arguments $frontendArgs -WorkingDirectory $ClientDir -WaitUrl "http://127.0.0.1:$FrontendPort" -WaitLabel 'Frontend'
    $browserUrl = "http://127.0.0.1:$FrontendPort"
}
if (-not $DryRun) { Write-StateFile -BackendPid $backendPid -FrontendPid $frontendPid -BrowserUrl $browserUrl }
if (-not $NoBrowser) {
    if ($DryRun) { Write-Step "[dry-run] Would open browser: $browserUrl" 'Yellow' } else { Start-Process $browserUrl | Out-Null }
}
Write-Step 'LangSuite launcher prepared:' 'Green'
Write-Step "  Surface  -> $SurfaceMode" 'Green'
Write-Step "  Backend  -> http://127.0.0.1:$BackendPort" 'Green'
if ($SurfaceMode -eq 'editor') { Write-Step "  Frontend -> http://127.0.0.1:$FrontendPort" 'Green' } else { Write-Step "  Play mode -> $browserUrl" 'Green' }
if ($DryRun) { Write-Step 'Dry-run mode only validated launch prerequisites and command composition.' 'Yellow' }
