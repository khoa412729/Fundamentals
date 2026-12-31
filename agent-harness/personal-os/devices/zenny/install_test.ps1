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
    & "$PSScriptRoot/install.ps1" $dir -Rollback
    if ((Get-FileHash $live).Hash -ne $old) { throw 'Rollback mismatch' }
    & "$PSScriptRoot/install.ps1" $dir -Rollback
    if ((Get-FileHash $live).Hash -ne $new) { throw 'Restore mismatch' }
    'PASS update, rollback and restore'
} finally { Remove-Item -LiteralPath $dir -Recurse -Force }
