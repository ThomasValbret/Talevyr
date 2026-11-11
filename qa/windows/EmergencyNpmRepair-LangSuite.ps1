[CmdletBinding()]
param(
    [switch]$WipeUserNpmState,
    [switch]$SkipFrontendBuild,
    [switch]$DryRun,
    [string]$LogPath
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$ClientDir = Join-Path $ProjectRoot 'client'
$NodeModulesDir = Join-Path $ClientDir 'node_modules'
$DistDir = Join-Path $ClientDir 'dist'
$TsBuildInfoPath = Join-Path $ClientDir 'tsconfig.tsbuildinfo'
$UserNpmDir = Join-Path $HOME '.npm'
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
    if ($parent) { New-Item -ItemType Directory -Force -Path $parent | Out-Null }
    Set-Content -Path $resolvedPath -Value $Header
    return $resolvedPath
}

function Require-Path {
    param([string]$PathToCheck, [string]$Label)
    if (-not (Test-Path $PathToCheck)) { throw "$Label was not found at $PathToCheck" }
}

function Require-Command {
    param([string]$Name)
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) { throw "Required command '$Name' was not found in PATH." }
}

function Remove-IfExists {
    param([string]$Target)
    if (-not (Test-Path $Target)) { return }
    if ($DryRun) {
        Write-Step "[dry-run] Would remove $Target" 'Yellow'
        return
    }
    Remove-Item $Target -Recurse -Force
    Write-Step "Removed $Target"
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
        if ($status -eq 0) { return }
        $joined = ($npmOutput | Out-String)
        if (-not (Test-NpmTransientNetworkFailure $joined)) {
            throw "npm $mode failed without a transient network signature; not retrying. Exit code: $status"
        }
        if ($attempt -ge $NpmInstallMaxAttempts) {
            Write-Step "npm $mode failed after retrying transient npm network errors." 'Yellow'
            Write-Step 'Hint: check npm registry/proxy connectivity, then rerun emergency repair with a clean user npm state if needed.' 'Yellow'
            throw "npm $mode failed after retrying transient npm network errors. Exit code: $status"
        }
        Write-Step 'Detected transient npm network failure; verifying npm cache and retrying...' 'Yellow'
        try { & npm cache verify *> $null } catch {}
        Start-Sleep -Seconds ([Math]::Min(8, 2 * $attempt))
    }
}

$LogPath = Initialize-LogFile -RequestedPath $LogPath -Header "LangSuite emergency npm repair log $(Get-Date -Format s)"
Require-Path (Join-Path $ClientDir 'package.json') 'Frontend package.json'
Require-Command npm
Require-Command node

Write-Step 'Running in user-scope npm repair mode on Windows.'
& (Join-Path $PSScriptRoot 'Stop-LangSuite.ps1') *> $null

Write-Step 'Cleaning project-local frontend state...'
Remove-IfExists $NodeModulesDir
Remove-IfExists $DistDir
Remove-IfExists $TsBuildInfoPath

if ($WipeUserNpmState) {
    Write-Step 'Cleaning user npm cache/log state...'
    Remove-IfExists (Join-Path $UserNpmDir '_cacache')
    Remove-IfExists (Join-Path $UserNpmDir '_logs')
    Remove-IfExists (Join-Path $UserNpmDir '_update-notifier-last-checked')
} else {
    Write-Step 'Keeping broader user ~/.npm state; only npm cache clean/verify will run.'
}

if ($DryRun) {
    Write-Step '[dry-run] Would run: npm cache clean --force' 'Yellow'
    Write-Step '[dry-run] Would run: npm cache verify' 'Yellow'
    Write-Step '[dry-run] Skipped frontend dependency restore/build commands' 'Yellow'
} else {
    Write-Step 'Cleaning npm cache...'
    try { & npm cache clean --force } catch {}
    try { & npm cache verify } catch {}
    Push-Location $ClientDir
    try {
        Invoke-NpmDependencyInstallWithRetry
        if (-not $SkipFrontendBuild) {
            npm run build
        }
    } finally {
        Pop-Location
    }
}

Write-Step ''
Write-Step 'LangSuite emergency npm repair complete.'
if ($DryRun) {
    Write-Step 'Dry-run mode only described the npm repair plan.' 'Yellow'
}
