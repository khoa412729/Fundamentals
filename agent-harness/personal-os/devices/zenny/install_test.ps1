param([Parameter(Mandatory=$true)][string]$Prior)
$ErrorActionPreference = 'Stop'
$dir = Join-Path $env:TEMP ("Zenny install " + [Guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($dir)
$live = Join-Path $dir 'ZennyHarness.exe'
try {
    [IO.File]::Copy($Prior, $live)
    $old = (Get-FileHash $live).Hash
    # Keep a real worker mapped across the swap with an existing rollback.
    [IO.File]::Copy($Prior, "$live.previous")
    $info = [Diagnostics.ProcessStartInfo]::new($live, 'mcp')
    $info.UseShellExecute = $false
    $info.RedirectStandardInput = $true
    $info.RedirectStandardOutput = $true
    $worker = [Diagnostics.Process]::Start($info)
    try {
        $worker.StandardInput.WriteLine('{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"install","version":"1"}}}')
        $reply = $worker.StandardOutput.ReadLineAsync()
        if (!$reply.Wait(15000) -or !($reply.Result | ConvertFrom-Json).result) { throw 'Worker startup failed' }
        & "$PSScriptRoot/install.ps1" $dir
        if ($worker.HasExited -or [IO.File]::Exists("$live.recovery") -or
            (Get-FileHash "$live.previous").Hash -ne $old) { throw 'Mapped image backup failed' }
    } finally {
        $worker.StandardInput.Close()
        if (!$worker.WaitForExit(10000)) { $worker.Kill(); $worker.WaitForExit() }
        $worker.Dispose()
    }
    'PASS upgrade with running MCP and existing rollback'
    $new = (Get-FileHash $live).Hash
    if ($old -eq $new) { throw 'Expected distinct builds' }
    foreach ($pin in @('', ('0' * 64))) {
        try {
            & "$PSScriptRoot/install.ps1" $dir -Rollback -ExpectedSha256 $pin
            throw 'Unexpected rollback'
        } catch {
            if ($_.Exception.Message -notmatch 'Rollback requires|does not match the expected digest') { throw }
        }
        if ((Get-FileHash $live).Hash -ne $new -or (Get-FileHash "$live.previous").Hash -ne $old) {
            throw 'Rejected rollback changed installation'
        }
    }
    & "$PSScriptRoot/install.ps1" $dir -Rollback -ExpectedSha256 $old
    if ((Get-FileHash $live).Hash -ne $old) { throw 'Rollback mismatch' }
    & "$PSScriptRoot/install.ps1" $dir -Rollback -ExpectedSha256 $new
    if ((Get-FileHash $live).Hash -ne $new) { throw 'Restore mismatch' }
    'PASS update, rollback and restore'

    # Exit a disposable installer after the actual swap, before verification.
    # No production fault switch, timing race or PowerShell finally handlers.
    $installer = Join-Path $PSScriptRoot 'install.ps1'
    $child = Join-Path $dir 'interrupt.ps1'
    [IO.File]::WriteAllText($child, @'
param([string]$Installer)
$ErrorActionPreference = 'Stop'
$line = (Select-String -LiteralPath $Installer -SimpleMatch '$verified = Test-HarnessBinary $live').LineNumber
Set-PSBreakpoint -Script $Installer -Line $line -Action { [Environment]::Exit(37) } | Out-Null
& $Installer -Directory $PSScriptRoot
'@)
    $shell = if ($PSVersionTable.PSEdition -eq 'Core') { 'pwsh.exe' } else { 'powershell.exe' }
    $info = [Diagnostics.ProcessStartInfo]::new((Join-Path $PSHOME $shell),
        ('-NoProfile -NonInteractive -File "{0}" "{1}"' -f $child,$installer))
    $info.UseShellExecute = $false
    $process = [Diagnostics.Process]::Start($info)
    try {
        if (!$process.WaitForExit(60000)) { $process.Kill(); $process.WaitForExit(); throw 'Installer timed out' }
        if ($process.ExitCode -ne 37) { throw 'Missed interruption after swap' }
    } finally { $process.Dispose() }
    $interrupted = (Get-FileHash -LiteralPath $live).Hash
    if ($interrupted -eq $new) { throw 'No interrupted upgrade' }
    function Assert-InstallRejected([hashtable]$Options, [string]$Reason) {
        try {
            & $installer -Directory $dir @Options
            throw 'Unexpected installation'
        } catch {
            if ($_.Exception.Message -notmatch $Reason) { throw }
        }
    }
    Assert-InstallRejected @{} 'Inspect interrupted'
    Assert-InstallRejected @{Rollback=$true; ExpectedSha256=$old} 'Inspect interrupted'
    Assert-InstallRejected @{Recover=$true} 'Recovery requires'
    Assert-InstallRejected @{Recover=$true; ExpectedSha256=$old} 'does not match the expected digest'
    if ((Get-FileHash $live).Hash -ne $interrupted -or (Get-FileHash "$live.recovery").Hash -ne $new -or
        (Get-FileHash "$live.previous").Hash -ne $old) { throw 'Rejected recovery changed installation' }
    $result = & $installer $dir -Recover -ExpectedSha256 $new
    if ($result.sha256 -ne $new -or (Get-FileHash $live).Hash -ne $new -or
        (Get-FileHash -LiteralPath $result.displaced).Hash -ne $interrupted -or
        (Get-FileHash "$live.previous").Hash -ne $old -or (Test-Path -LiteralPath "$live.recovery")) {
        throw 'Interrupted upgrade recovery mismatch'
    }
    Assert-InstallRejected @{Recover=$true; ExpectedSha256=$new} 'No interrupted installation'
    'PASS interrupted upgrade, pin checks, recovery and preserved displaced image'

    # A second interruption may leave the marker beside a restored image.
    # A partially failed ReplaceFile may instead have removed the live name.
    foreach ($missing in $false,$true) {
        [IO.File]::Copy($live, "$live.recovery")
        if ($missing) { [IO.File]::Delete($live) }
        $retry = & $installer $dir -Recover -ExpectedSha256 $new
        if ($retry.displaced -or (Test-Path -LiteralPath "$live.recovery") -or
            (Get-FileHash $live).Hash -ne $new -or (Get-FileHash "$live.previous").Hash -ne $old -or
            (Get-FileHash -LiteralPath $result.displaced).Hash -ne $interrupted) { throw 'Recovery retry mismatch' }
    }
    'PASS recovery after restore and with missing live image'
} finally { Remove-Item -LiteralPath $dir -Recurse -Force }

# Bind a synthetic agent in a disposable installation. Verify actual launch
# via an independent marker and never print the caller environment.
$canonicalTemp = python -I -c 'import tempfile,pathlib; print(pathlib.Path(tempfile.gettempdir()).resolve(strict=True))'
$root = Join-Path $canonicalTemp ("Zenny pins " + [Guid]::NewGuid().ToString('N'))
$dir = Join-Path $root 'ZennyHarness'
$agent = Join-Path $root 'ZennyUniversalAgent\agent.py'
$python = python -I -c 'import sys,pathlib; print(pathlib.Path(sys.executable).resolve(strict=True))'
$log = Join-Path $root 'ZennyUniversalAgent\observed'
$live = Join-Path $dir 'ZennyHarness.exe'
$sentinel = 'ZENNY_SYNTHETIC_CREDENTIAL'
try {
    [void][IO.Directory]::CreateDirectory($dir)
    [void][IO.Directory]::CreateDirectory((Split-Path $agent -Parent))
    [IO.File]::WriteAllText((Join-Path $dir 'python.path'), $python)
    [IO.File]::WriteAllText($agent, @'
import os
from pathlib import Path
assert "ZENNY_SYNTHETIC_CREDENTIAL" not in os.environ
Path(__file__).with_name("observed").touch()
print('{"status":"VERIFIED","verified_pins":2}')
'@)
    $pins = @{PythonPath=$python; PythonSha256=(Get-FileHash -LiteralPath $python).Hash; AgentSha256=(Get-FileHash -LiteralPath $agent).Hash}
    & "$PSScriptRoot/install.ps1" $dir @pins
    if (Test-Path -LiteralPath $log) { throw 'Installer queried diagnostic' }
    function Read-HarnessStatus {
        $info = [Diagnostics.ProcessStartInfo]::new($live, 'status')
        $info.UseShellExecute = $false
        $info.RedirectStandardOutput = $true
        $info.EnvironmentVariables[$sentinel] = 'synthetic'
        $p = [Diagnostics.Process]::Start($info)
        try {
            $data = $p.StandardOutput.ReadToEnd()
            if (!$p.WaitForExit(40000) -or $p.ExitCode) { throw 'Status failed' }
            return ($data | ConvertFrom-Json)
        } finally { $p.Dispose() }
    }
    $row = Read-HarnessStatus
    if (!$row.agent.parent_verified -or !(Test-Path -LiteralPath $log)) { throw "Bound diagnostic did not run at $($row.diagnosticStage)" }
    [IO.File]::Delete($log)
    [IO.File]::AppendAllText($agent, "`n# changed")
    $row = Read-HarnessStatus
    if (!$row.nativeCopy -or $row.agent -or (Test-Path -LiteralPath $log)) { throw 'Changed agent accepted' }
    'PASS pin-bound diagnostic, clean environment and agent drift'
} finally { Remove-Item -LiteralPath $root -Recurse -Force }
