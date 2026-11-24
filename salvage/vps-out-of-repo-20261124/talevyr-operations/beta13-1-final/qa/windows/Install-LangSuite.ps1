[CmdletBinding()]
param(
    [switch]$ReinstallNodeModules,
    [switch]$SkipFrontendBuild,
    [switch]$SkipDbInit,
    [switch]$CreateDesktopShortcut,
    [switch]$CreateStartMenuShortcut,
    [switch]$DryRun,
    [ValidateSet('jdr', 'editor')]
    [string]$SurfaceMode = 'jdr',
    [string]$LogPath
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$ClientDir = Join-Path $ProjectRoot 'client'
$VenvDir = Join-Path $ProjectRoot '.venv'
$PythonExe = Join-Path $VenvDir 'Scripts\python.exe'
$NodeModulesDir = Join-Path $ClientDir 'node_modules'
$FullRequirementsPath = Join-Path $ProjectRoot 'requirements.txt'
$JdrRequirementsPath = Join-Path $ProjectRoot 'requirements-jdr.txt'
$RequirementsPath = if ($SurfaceMode -eq 'jdr' -and (Test-Path $JdrRequirementsPath)) { $JdrRequirementsPath } else { $FullRequirementsPath }
$PackageJsonPath = Join-Path $ClientDir 'package.json'
$ShortcutScript = Join-Path $PSScriptRoot 'CreateShortcuts-LangSuite.ps1'
$NpmInstallMaxAttempts = 3
$NpmFetchRetries = 5
$NpmFetchRetryMinTimeoutMs = 2000
$NpmFetchRetryMaxTimeoutMs = 120000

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

function Require-Command {
    param([string]$Name)
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "Required command '$Name' was not found in PATH."
    }
}

function Invoke-External {
    param([string]$Label, [scriptblock]$Action)
    Write-Step $Label
    if ($DryRun) {
        Write-Step "[dry-run] Skipped: $Label" 'Yellow'
        return
    }
    & $Action
}

function Test-NpmTransientNetworkFailure {
    param([string]$Text)
    return $Text -match 'ECONNRESET|ETIMEDOUT|EAI_AGAIN|ENOTFOUND|ECONNREFUSED|socket hang up|network request to .+ failed'
}

function Invoke-NpmDependencyInstallWithRetry {
    $mode = if (Test-Path (Join-Path $ClientDir 'package-lock.json')) { 'ci' } else { 'install' }
    $commonFlags = @(
        '--fetch-retries', "$NpmFetchRetries",
        '--fetch-retry-mintimeout', "$NpmFetchRetryMinTimeoutMs",
        '--fetch-retry-maxtimeout', "$NpmFetchRetryMaxTimeoutMs",
        '--prefer-offline',
        '--no-audit',
        '--no-fund'
    )
    for ($attempt = 1; $attempt -le $NpmInstallMaxAttempts; $attempt++) {
        Write-Step "Running npm $mode (attempt $attempt/$NpmInstallMaxAttempts)..."
        $npmOutput = if ($mode -eq 'ci') { & npm ci @commonFlags 2>&1 } else { & npm install @commonFlags 2>&1 }
        if ($null -ne $npmOutput) {
            $npmOutput | ForEach-Object { Write-Host $_; if ($LogPath) { Add-Content -Path $LogPath -Value $_ } }
        }
        $status = $LASTEXITCODE
        if ($status -eq 0) {
            return
        }
        $joined = ($npmOutput | Out-String)
        if (-not (Test-NpmTransientNetworkFailure $joined)) {
            throw "npm $mode failed without a transient network signature; not retrying. Exit code: $status"
        }
        if ($attempt -ge $NpmInstallMaxAttempts) {
            Write-Step "npm $mode failed after retrying transient npm network errors." 'Yellow'
            Write-Step 'Hint: check npm registry/proxy connectivity, then rerun install. Hard reset with clean npm cache can help if the local cache is corrupted.' 'Yellow'
            throw "npm $mode failed after retrying transient npm network errors. Exit code: $status"
        }
        Write-Step 'Detected transient npm network failure; verifying npm cache and retrying...' 'Yellow'
        try { & npm cache verify *> $null } catch {}
        Start-Sleep -Seconds ([Math]::Min(8, 2 * $attempt))
    }
}

$LogPath = Initialize-LogFile -RequestedPath $LogPath -Header "Graphwrite-RPG install log $(Get-Date -Format s)"

Require-Path $RequirementsPath 'Backend requirements file'
$DependencyProfile = if ($SurfaceMode -eq 'jdr') { 'JDR minimal' } else { 'Editor/full' }
Write-Step ("Dependency profile: {0} · {1}" -f $DependencyProfile, (Split-Path -Leaf $RequirementsPath))
if ($SurfaceMode -eq 'editor') {
    Require-Path $PackageJsonPath 'Frontend package.json'
    Require-Command npm
}

function Resolve-ProjectPythonLauncher {
    # Prefer Python 3.12/3.11 when available; newer Python may be less stable with uvicorn/FastAPI in this branch.
    if (Get-Command py -ErrorAction SilentlyContinue) {
        try { & py -3.12 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" *> $null; if ($LASTEXITCODE -eq 0) { return @{ FilePath = 'py'; Args = @('-3.12') } } } catch {}
        try { & py -3.11 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" *> $null; if ($LASTEXITCODE -eq 0) { return @{ FilePath = 'py'; Args = @('-3.11') } } } catch {}
        try { & py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" *> $null; if ($LASTEXITCODE -eq 0) { return @{ FilePath = 'py'; Args = @('-3') } } } catch {}
    }
    if (Get-Command python -ErrorAction SilentlyContinue) {
        return @{ FilePath = 'python'; Args = @() }
    }
    throw "Python 3.11+ was not found. Install Python 3.12/3.11 if possible, or enable the 'py' launcher first."
}

$ProjectPython = Resolve-ProjectPythonLauncher
Write-Step ("Using Python launcher: {0} {1}" -f $ProjectPython.FilePath, ($ProjectPython.Args -join ' '))

function Test-VenvSupport {
    if ($DryRun) {
        try { & $ProjectPython.FilePath @($ProjectPython.Args + @('-m', 'venv', '--help')) *> $null } catch {
            Write-Step "[dry-run] Python venv support looks unavailable; install a standard Python 3 build with venv before a real install." 'Yellow'
        }
        return
    }
    try { & $ProjectPython.FilePath @($ProjectPython.Args + @('-m', 'venv', '--help')) *> $null } catch {
        throw "Python venv support is unavailable. Install a standard Python 3 build with venv before running the installer."
    }
}

function Ensure-VirtualEnv {
    if ($DryRun) {
        if (-not (Test-Path $VenvDir)) {
            Write-Step "[dry-run] Would create Python virtual environment in $VenvDir" 'Yellow'
        } elseif (-not (Test-Path $PythonExe)) {
            Write-Step "[dry-run] Would recreate incomplete Python virtual environment in $VenvDir" 'Yellow'
        } else {
            Write-Step '[dry-run] Verified Python virtual environment shape.' 'Yellow'
        }
        return
    }

    $needsCreate = $false
    if (-not (Test-Path $VenvDir)) {
        $needsCreate = $true
    } elseif (-not (Test-Path $PythonExe)) {
        Write-Step "Existing virtual environment is incomplete (missing python.exe); recreating $VenvDir" 'Yellow'
        Remove-Item $VenvDir -Recurse -Force
        $needsCreate = $true
    } else {
        & $PythonExe -m pip --version *> $null
        if ($LASTEXITCODE -ne 0) {
            Write-Step "Existing virtual environment is incomplete (pip unavailable); recreating $VenvDir" 'Yellow'
            Remove-Item $VenvDir -Recurse -Force
            $needsCreate = $true
        }
    }

    if ($needsCreate) {
        Invoke-External "Creating Python virtual environment in $VenvDir" {
            & $ProjectPython.FilePath @($ProjectPython.Args + @('-m', 'venv', $VenvDir))
        }
    }
}

Test-VenvSupport
Ensure-VirtualEnv

if (-not $DryRun) {
    Require-Path $PythonExe 'Virtual environment python.exe'
}

Invoke-External 'Installing backend dependencies...' {
    & $PythonExe -m pip install --upgrade pip
    & $PythonExe -m pip install -r $RequirementsPath
}

if ($SurfaceMode -eq 'editor') {
    if ($ReinstallNodeModules -and (Test-Path $NodeModulesDir)) {
        Invoke-External 'Removing existing node_modules before reinstall...' {
            Remove-Item $NodeModulesDir -Recurse -Force
        }
    }

    Write-Step 'Installing frontend dependencies for editor mode...'
    if (-not $DryRun) { Push-Location $ClientDir }
    try {
        Invoke-External 'Running npm dependency install with retry' { Invoke-NpmDependencyInstallWithRetry }

        if (-not $SkipFrontendBuild) {
            Invoke-External 'Building frontend assets with npm run build' { npm run build }
        }
    } finally {
        if (-not $DryRun) { Pop-Location }
    }
} else {
    Write-Step 'JDR install mode: skipping frontend npm dependencies and Vite build. /play, /player and /table are served by the backend static shell.' 'Yellow'
}

Write-Step 'Running Graphwrite-RPG provider configuration doctor (non-fatal)...'
if ($DryRun) {
    Write-Step '[dry-run] Would validate provider contracts and configured credential environment names.' 'Yellow'
} else {
    $doctorArgs = @((Join-Path $ProjectRoot 'qa\provider_doctor.py'), '--no-network')
    if ($env:GRAPHWRITE_PROVIDER_PROBE -eq '1') { $doctorArgs = @((Join-Path $ProjectRoot 'qa\provider_doctor.py')) }
    & $PythonExe @doctorArgs
    if ($LASTEXITCODE -ne 0) { Write-Step 'Provider Doctor reported a configuration issue; install continues because providers can be configured later.' 'Yellow' }
}

if (-not $SkipDbInit) {
    Invoke-External 'Initializing local database state...' {
        Push-Location $ProjectRoot
        try {
            & $PythonExe -c "import db; print('Graphwrite-RPG DB initialized')"
        } finally {
            Pop-Location
        }
    }
}

if ($CreateDesktopShortcut -or $CreateStartMenuShortcut) {
    Invoke-External 'Creating optional Windows shortcuts...' {
        & $ShortcutScript -Desktop:$CreateDesktopShortcut -StartMenu:$CreateStartMenuShortcut -DryRun:$DryRun -LogPath $LogPath
    }
}

Write-Step ''
Write-Step 'Graphwrite-RPG install complete.' 'Green'
Write-Step "Launcher: $ProjectRoot\GraphwriteRPGLauncher.bat" 'Green'
Write-Step "Manager:  $ProjectRoot\GraphwriteRPGLauncher.pyw" 'Green'
if ($DryRun) {
    Write-Step 'Dry-run mode only validated paths, prerequisites, and intended commands.' 'Yellow'
}
