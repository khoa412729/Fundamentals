# Run only a disposable copy with both known-folder lookups removed.
# No user shortcut, application, shell refresh or live installation is touched.
$ErrorActionPreference = 'Stop'
$source = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'switch_shortcuts.ps1'))
$source = $source.Replace("[Environment]::GetFolderPath('DesktopDirectory')", '(Join-Path $PSScriptRoot "Desktop")')
$source = $source.Replace("[Environment]::GetFolderPath('Programs')", '(Join-Path $PSScriptRoot "Programs")')
if ($source.Contains('GetFolderPath') -or !$source.Contains('Join-Path $PSScriptRoot "Desktop"') -or
    !$source.Contains('Join-Path $PSScriptRoot "Programs"')) { throw 'Unexpected known folder implementation' }
$temp = Join-Path ([IO.Path]::GetTempPath()) ('Zenny links ' + [Guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($temp)
$shell = New-Object -ComObject WScript.Shell
function Set-FixtureLink([string]$Name, [string]$Argument) {
    $link = $shell.CreateShortcut((Join-Path $temp "$Name\Zenny Harness.lnk"))
    try {
        $link.TargetPath = $old
        $link.WorkingDirectory = [IO.Path]::GetDirectoryName($old)
        $link.IconLocation = "$old,0"
        $link.Description = "Test $Name"
        $link.Arguments = $Argument
        $link.Save()
    } finally { [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($link) }
}
function Get-FixtureHashes {
    foreach ($name in 'Desktop','Programs') {
        (Get-FileHash -LiteralPath (Join-Path $temp "$name\Zenny Harness.lnk")).Hash
    }
}
function Assert-Refused([string]$File, [hashtable]$Options) {
    $before = Get-FixtureHashes
    $failed = $false
    try { & $File @Options | Out-Null }
    catch { $failed = $true }
    if (!$failed -or ($before -join ' ') -ne ((Get-FixtureHashes) -join ' ')) {
        throw 'Refusal failed or changed links'
    }
}
try {
    foreach ($folder in 'Old','New','Desktop','Programs') {
        [void][IO.Directory]::CreateDirectory((Join-Path $temp $folder))
    }
    $old = Join-Path $temp 'Old\ZennyHarness.exe'
    $new = Join-Path $temp 'New\ZennyHarness.exe'
    [IO.File]::WriteAllText($old,'old')
    [IO.File]::WriteAllText($new,'new')
    $testScript = Join-Path $temp 'switch.ps1'
    $faultScript = Join-Path $temp 'interrupt.ps1'
    [IO.File]::WriteAllText($testScript,$source)
    $swap = '[IO.File]::Replace($item.temp, $item.file, $item.displaced)'
    if (!$source.Contains($swap)) { throw 'Missing publication point' }
    [IO.File]::WriteAllText($faultScript,$source.Replace($swap, ($swap + "; throw 'fixture interruption'")))
    $options = @{SourceExe=$old; SourceSha256=(Get-FileHash -LiteralPath $old).Hash
        TargetExe=$new; ExpectedSha256=(Get-FileHash -LiteralPath $new).Hash
        BackupDirectory=(Join-Path $temp 'backup')}
    Set-FixtureLink 'Desktop' ''
    Set-FixtureLink 'Programs' 'unexpected'
    Assert-Refused $testScript $options
    if (Test-Path -LiteralPath $options.BackupDirectory) { throw 'Preflight created backup on invalid arguments' }
    Set-FixtureLink 'Programs' ''
    $before = Get-FixtureHashes
    $fault = $options.Clone()
    $fault.BackupDirectory = Join-Path $temp 'interrupted'
    Assert-Refused $faultScript $fault
    if (![IO.File]::Exists((Join-Path $fault.BackupDirectory 'receipt.json'))) { throw 'Missed transaction' }
    $result = & $testScript @options
    if ($result.status -ne 'VERIFIED' -or $result.rolledBack) { throw 'Migration failed' }
    $index = 0
    foreach ($name in 'Desktop','Programs') {
        $backup = Join-Path $options.BackupDirectory "$name.lnk.bak"
        if ((Get-FileHash -LiteralPath $backup).Hash -ne $before[$index++]) { throw 'Backup bytes changed' }
        $link = $shell.CreateShortcut((Join-Path $temp "$name\Zenny Harness.lnk"))
        try {
            if ($link.TargetPath -ne $new -or $link.Arguments -or $link.Description -cne "Test $name" -or
                $link.WorkingDirectory -ne [IO.Path]::GetDirectoryName($new)) { throw 'Invalid new shortcut' }
        } finally { [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($link) }
    }
    $restore = $options.Clone()
    $restore.Rollback = $true
    $restore.ReceiptSha256 = '0' * 64
    Assert-Refused $testScript $restore
    $restore.ReceiptSha256 = $result.receiptSha256
    $verified = & $testScript @restore
    if (!$verified.rolledBack -or ($before -join ' ') -ne ((Get-FixtureHashes) -join ' ')) {
        throw 'Rollback failed to restore original bytes'
    }
    foreach ($invalid in '..','..\Old','Old\New','C:\Old') {
        $bad = $options.Clone()
        $bad.DesktopSubfolder = $invalid
        $bad.BackupDirectory = Join-Path $temp 'invalid'
        Assert-Refused $testScript $bad
    }
    $group = 'My tools'
    $dir = Join-Path $temp "Desktop\$group"
    [void][IO.Directory]::CreateDirectory($dir)
    Set-FixtureLink "Desktop\$group" ''
    $nested = Join-Path $dir 'Zenny Harness.lnk'
    $original = (Get-FileHash -LiteralPath $nested).Hash
    $options.DesktopSubfolder = $group
    $options.BackupDirectory = Join-Path $temp 'nested'
    $result = & $testScript @options
    if ($shell.CreateShortcut($nested).TargetPath -ne $new -or (Get-FixtureHashes)[0] -ne $before[0]) {
        throw 'Expected only the selected Desktop shortcut to change'
    }
    $options.Rollback = $true
    $options.ReceiptSha256 = $result.receiptSha256
    $wrongFolder = $options.Clone()
    $wrongFolder.Remove('DesktopSubfolder')
    Assert-Refused $testScript $wrongFolder
    $verified = & $testScript @options
    if (!$verified.rolledBack -or (Get-FileHash -LiteralPath $nested).Hash -ne $original -or
        ($before -join ' ') -ne ((Get-FixtureHashes) -join ' ')) { throw 'Nested restore failed' }
    'PASS root and nested shortcuts, refusal, mid-swap rollback, exact backup and pinned restore'
} finally {
    [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($shell)
    Remove-Item -LiteralPath $temp -Recurse -Force
}
