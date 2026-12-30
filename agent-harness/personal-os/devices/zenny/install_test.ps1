param([Parameter(Mandatory=$true)][string]$Prior)
$ErrorActionPreference = 'Stop'
$dir = Join-Path $env:TEMP ("Zenny install " + [Guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($dir)
$live = Join-Path $dir 'ZennyHarness.exe'
try {
    [IO.File]::Copy($Prior, $live)
    $old = (Get-FileHash $live).Hash
    & "$PSScriptRoot/install.ps1" $dir
    $new = (Get-FileHash $live).Hash
    if ($old -eq $new) { throw 'Expected distinct builds' }
    & "$PSScriptRoot/install.ps1" $dir -Rollback
    if ((Get-FileHash $live).Hash -ne $old) { throw 'Rollback mismatch' }
    & "$PSScriptRoot/install.ps1" $dir -Rollback
    if ((Get-FileHash $live).Hash -ne $new) { throw 'Restore mismatch' }
    'PASS update, rollback and restore'
} finally { Remove-Item -LiteralPath $dir -Recurse -Force }
