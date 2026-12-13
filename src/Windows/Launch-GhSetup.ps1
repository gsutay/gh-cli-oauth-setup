# Windows PowerShell 5.1+ or PowerShell 7. Run as your normal user.
[CmdletBinding()]
param([Parameter(ValueFromRemainingArguments=$true)][string[]]$SetupArgs)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$BootstrapLog = $null
try {
    if ($env:OS -ne 'Windows_NT') { throw 'Use the shell launchers on Linux/macOS.' }
    $Principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
    if ($Principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        throw 'Use non-administrator PowerShell. Approve installer UAC prompts separately.'
    }
    $PackageDir = Split-Path -Parent $PSScriptRoot
    function Find-SetupPython {
        $Candidates = @()
        $Launcher = Get-Command py.exe -ErrorAction SilentlyContinue
        if ($Launcher) {
            try {
                $Found = & $Launcher.Source -3 -c 'import sys; print(sys.executable) if sys.version_info >= (3,9) else None' 2>$null
                if ($LASTEXITCODE -eq 0 -and $Found -and (Test-Path -LiteralPath $Found)) { return $Found }
            } catch { } # A stale launcher must not prevent checking other installations.
        }
        $PythonCommand = Get-Command python.exe -ErrorAction SilentlyContinue
        if ($PythonCommand -and $PythonCommand.Source -notmatch 'WindowsApps') { $Candidates += $PythonCommand.Source }
        $Candidates += (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\python.exe')
        $Candidates += (Join-Path $env:ProgramFiles 'Python313\python.exe')
        foreach ($Candidate in $Candidates) {
            if (Test-Path -LiteralPath $Candidate) {
                try {
                    & $Candidate -c 'import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)' 2>$null
                    if ($LASTEXITCODE -eq 0) { return $Candidate }
                } catch { }
            }
        }
        return $null
    }
    $PythonExe = Find-SetupPython
    if (-not $PythonExe) {
        $Winget = Get-Command winget.exe -ErrorAction SilentlyContinue
        if (-not $Winget) { throw 'Install/update Microsoft App Installer (WinGet), then rerun.' }
        $LogDir = Join-Path $PackageDir 'logs'
        New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
        $Identity = [Security.Principal.WindowsIdentity]::GetCurrent().Name
        & icacls.exe $LogDir /inheritance:r /grant:r ($Identity + ':(OI)(CI)F') | Out-Null
        if ($LASTEXITCODE -ne 0) { throw 'Could not protect the bootstrap log directory.' }
        Get-ChildItem -LiteralPath $LogDir -File -Filter 'bootstrap-*.log' |
            Where-Object { $_.Name -match '^bootstrap-[A-Za-z0-9]{8,32}\.log$' -and -not ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) } |
            Remove-Item -Force
        $BootstrapLog = Join-Path $LogDir ('bootstrap-' + [guid]::NewGuid().ToString('N') + '.log')
        Write-Host 'Installing required Python runtime. This may take several minutes.'
        & $Winget.Source install --id Python.Python.3.13 --exact --source winget --scope user --silent --accept-source-agreements --accept-package-agreements --disable-interactivity 2>&1 |
            ForEach-Object {
                $Line = [string]$_
                if ($Line -match '(?i)authorization:|access_token|refresh_token|oauth_token|client_secret') { '[REDACTED SENSITIVE LINE]' }
                else {
                    $Line -replace '(gh[pousr]_[A-Za-z0-9_]+|github_pat_[A-Za-z0-9_]+)', '[REDACTED]' -replace '(https?://)[^ /@:]+:[^ /@]+@', '$1[REDACTED]@'
                }
            } |
            Out-File -FilePath $BootstrapLog -Encoding utf8
        $PythonExe = Find-SetupPython
        if (-not $PythonExe) { throw 'Python bootstrap did not provide Python 3.9+. Reopen PowerShell or install approved Python and rerun.' }
    }
    # Do not use Start-Transcript: OAuth device codes must remain terminal-only.
    & $PythonExe (Join-Path $PackageDir 'lib\setup.py') @SetupArgs
    exit $LASTEXITCODE
} catch {
    Write-Error ('Launcher failed: ' + $_.Exception.Message) -ErrorAction Continue
    if ($BootstrapLog) { Write-Host "Log: $BootstrapLog" }
    exit 10
}
