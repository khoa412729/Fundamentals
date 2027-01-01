# Switch only the two existing current-user shortcuts. Use a new private
# backup directory. For later reversal use the same arguments and add
# -Rollback -ReceiptSha256 <the independently retained receiptSha256>.
param(
    [Parameter(Mandatory=$true)][string]$SourceExe,
    [Parameter(Mandatory=$true)][string]$SourceSha256,
    [Parameter(Mandatory=$true)][string]$TargetExe,
    [Parameter(Mandatory=$true)][string]$ExpectedSha256,
    [Parameter(Mandatory=$true)][string]$BackupDirectory,
    [switch]$Rollback, [string]$ReceiptSha256,
    [string]$DesktopSubfolder = ''
)
$ErrorActionPreference = 'Stop'
$folders = [ordered]@{
    Desktop = [Environment]::GetFolderPath('DesktopDirectory')
    Programs = [Environment]::GetFolderPath('Programs')
}
if ($DesktopSubfolder) {
    if ($DesktopSubfolder.IndexOfAny([IO.Path]::GetInvalidFileNameChars()) -ge 0 -or
        $DesktopSubfolder -match '[ .]$' -or !$folders.Desktop) {
        throw 'Expected a single folder name directly under Desktop'
    }
    $folders.Desktop = [IO.Path]::Combine($folders.Desktop, $DesktopSubfolder)
}
$held = [Collections.Generic.List[IO.FileStream]]::new()
$items = @()
$wsh = $null

function Assert-ShortcutPath([string]$Path, [bool]$Folder) {
    if ($Path -notmatch '\A[A-Za-z]:\\[^:]+\z' -or $Path -match '[ .](\\|$)' -or
        [IO.Path]::GetFullPath($Path) -cne $Path -or [IO.DriveInfo]::new($Path.Substring(0,3)).DriveType -ne 'Fixed') {
        throw 'Absolute local paths on fixed drives required'
    }
    # A OneDrive Desktop can have cloud placeholders in its ancestry.
    # Only permit IO_REPARSE_TAG_CLOUD[_1..F] there. A junction, symlink,
    # unknown tag or failed inspection is never treated as a cloud folder.
    $shellPath = $Path -in $folders.Values -or [IO.Path]::GetDirectoryName($Path) -in $folders.Values
    while ($Path) {
        $attr = [IO.File]::GetAttributes($Path)
        if ($attr -band [IO.FileAttributes]::ReparsePoint) {
            if (!$shellPath) { throw 'Reparse point outside shortcut locations' }
            $query = Join-Path ([Environment]::SystemDirectory) 'fsutil.exe'
            $details = @(& $query reparsepoint query $Path)
            if ($LASTEXITCODE -ne 0 -or !$details.Count -or
                $details[0] -notmatch ':\s*0x9000[0-9a-f]01a\s*$') {
                throw 'Unsupported reparse point at shortcut location'
            }
        }
        if ([bool]($attr -band [IO.FileAttributes]::Directory) -ne $Folder) {
            throw 'Ordinary files and directories required'
        }
        $Path = [IO.Path]::GetDirectoryName($Path)
        $Folder = $true
    }
}

function Hold-HarnessImage([string]$Path, [string]$Pin) {
    Assert-ShortcutPath $Path $false
    if ([IO.Path]::GetFileName($Path) -ne 'ZennyHarness.exe' -or $Pin -notmatch '\A[a-f0-9]{64}\z') {
        throw 'Expected ZennyHarness.exe and a trusted SHA-256 digest'
    }
    $stream = [IO.File]::OpenRead($Path)
    $held.Add($stream)
    if ((Get-FileHash -InputStream $stream -Algorithm SHA256).Hash -ne $Pin) { throw 'Image digest mismatch' }
}

function Get-LinkDigest([string]$Path) {
    Assert-ShortcutPath $Path $false
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash
}

function Read-HarnessLink([string]$Path, [string]$Exe) {
    Assert-ShortcutPath $Path $false
    $link = $wsh.CreateShortcut($Path)
    try {
        $literal = [regex]::Escape($Exe)
        $icon = '\A(?:' + $literal + '|"' + $literal + '"),[ ]*0\z'
        if ($link.TargetPath -ne $Exe -or $link.WorkingDirectory -ne [IO.Path]::GetDirectoryName($Exe) -or
            $link.IconLocation -notmatch $icon -or ![string]::IsNullOrEmpty($link.Arguments)) {
            throw 'Shortcut target, working directory, icon or arguments differ'
        }
        return [string]$link.Description
    } finally { [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($link) }
}

function New-HarnessLink([string]$Path, [string]$Description) {
    $link = $wsh.CreateShortcut($Path)
    try {
        $link.TargetPath = $TargetExe
        $link.WorkingDirectory = [IO.Path]::GetDirectoryName($TargetExe)
        $link.IconLocation = "$TargetExe,0"
        $link.Arguments = ''
        $link.Description = $Description
        $link.Save()
    } finally { [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($link) }
    if ((Read-HarnessLink $Path $TargetExe) -cne $Description) { throw 'Staged shortcut description mismatch' }
}

try {
    if ($SourceExe -eq $TargetExe) { throw 'Choose distinct Harness images' }
    Hold-HarnessImage $SourceExe $SourceSha256
    Hold-HarnessImage $TargetExe $ExpectedSha256
    $wsh = New-Object -ComObject WScript.Shell
    $from = $SourceExe
    $to = $TargetExe
    if ($Rollback) { $from = $TargetExe; $to = $SourceExe }
    foreach ($name in $folders.Keys) {
        Assert-ShortcutPath ($folders[$name]) $true
        $file = Join-Path ($folders[$name]) 'Zenny Harness.lnk'
        $before = Get-LinkDigest $file
        $description = Read-HarnessLink $file $from
        $prefix = Join-Path ($folders[$name]) ('.zh-' + [Guid]::NewGuid().ToString('N'))
        $items += @{ name=$name; file=$file; before=$before; description=$description
            temp="$prefix.tmp"; displaced="$prefix.displaced" }
    }
    if ($items[0].file -eq $items[1].file) { throw 'Distinct shortcut paths required' }
    Assert-ShortcutPath ([IO.Path]::GetDirectoryName($BackupDirectory)) $true
    if ([IO.Path]::GetFullPath($BackupDirectory) -cne $BackupDirectory -or
        [IO.Path]::GetFileName($BackupDirectory) -notmatch '\A[^\\/:*?"<>|]+(?<![ .])\z') {
        throw 'Invalid backup location'
    }
    $receipt = Join-Path $BackupDirectory 'receipt.json'
    if ($Rollback) {
        Assert-ShortcutPath $BackupDirectory $true
        if ($ReceiptSha256 -notmatch '\A[a-f0-9]{64}\z' -or (Get-LinkDigest $receipt) -ne $ReceiptSha256) {
            throw 'Expected the original backup receipt digest'
        }
        $bytes = [IO.File]::ReadAllBytes($receipt)
        $hash = [Security.Cryptography.SHA256]::Create()
        try { $actual = [BitConverter]::ToString($hash.ComputeHash($bytes)).Replace('-','') }
        finally { $hash.Dispose() }
        if ($actual -ne $ReceiptSha256) { throw 'Backup receipt changed' }
        $record = [Text.Encoding]::UTF8.GetString($bytes) | ConvertFrom-Json
        if ($record.source -ne $SourceSha256 -or $record.target -ne $ExpectedSha256) { throw 'Backup image mismatch' }
        # Original receipts predate subfolder support and refer to Desktop itself.
        if ([string]$record.desktopSubfolder -ne $DesktopSubfolder) { throw 'Backup folder mismatch' }
    } else {
        if ($ReceiptSha256 -or (Test-Path -LiteralPath $BackupDirectory)) { throw 'Use a fresh backup directory' }
        New-Item -Path $BackupDirectory -ItemType Directory | Out-Null
        Assert-ShortcutPath $BackupDirectory $true
        $record = @{source=$SourceSha256; target=$ExpectedSha256}
        if ($DesktopSubfolder) { $record.desktopSubfolder = $DesktopSubfolder }
    }
    foreach ($item in $items) {
        $name = $item.name
        $original = Join-Path $BackupDirectory "$name.lnk.bak"
        if ($Rollback) {
            $item.candidate = $original
            $item.after = $record.$name.original
            if ($item.before -ne $record.$name.installed -or (Get-LinkDigest $original) -ne $item.after) {
                throw 'Backup or installed shortcut changed'
            }
        } else {
            [IO.File]::Copy($item.file, $original)
            if ((Get-LinkDigest $original) -ne $item.before) { throw 'Backup mismatch' }
            $staged = Join-Path $BackupDirectory "$name.lnk"
            New-HarnessLink $staged $item.description
            $item.candidate = "$staged.new"
            [IO.File]::Move($staged, $item.candidate)
            $item.after = Get-LinkDigest $item.candidate
            $record[$name] = @{original=$item.before; installed=$item.after}
        }
    }
    if (!$Rollback) {
        $bytes = [Text.Encoding]::UTF8.GetBytes(($record | ConvertTo-Json -Depth 4 -Compress))
        $stream = [IO.File]::Open($receipt, 'CreateNew', 'Write', 'None')
        try { $stream.Write($bytes, 0, $bytes.Length); $stream.Flush($true) }
        finally { $stream.Dispose() }
        $hash = [Security.Cryptography.SHA256]::Create()
        try { $ReceiptSha256 = [BitConverter]::ToString($hash.ComputeHash($bytes)).Replace('-','') }
        finally { $hash.Dispose() }
        if ((Get-LinkDigest $receipt) -ne $ReceiptSha256) { throw 'Backup receipt changed' }
    }
    try {
        foreach ($item in $items) {
            [IO.File]::Copy($item.candidate, $item.temp)
            if ((Get-LinkDigest $item.temp) -ne $item.after -or (Get-LinkDigest $item.file) -ne $item.before) {
                throw 'Concurrent shortcut or backup change'
            }
            [IO.File]::Replace($item.temp, $item.file, $item.displaced)
            if ((Get-LinkDigest $item.displaced) -ne $item.before) { throw 'Concurrent shortcut change' }
        }
        foreach ($item in $items) {
            if ((Get-LinkDigest $item.file) -ne $item.after -or
                (Read-HarnessLink $item.file $to) -cne $item.description) { throw 'Shortcut verification failed' }
        }
    } catch {
        $failure = $_
        $conflict = $false
        foreach ($item in $items) {
            if (![IO.File]::Exists($item.displaced)) { continue }
            try {
                $restore = Get-LinkDigest $item.displaced
                if (![IO.File]::Exists($item.file)) { [IO.File]::Move($item.displaced, $item.file) }
                elseif ((Get-LinkDigest $item.file) -eq $item.after) {
                    [IO.File]::Replace($item.displaced, $item.file, $item.temp)
                } else { throw 'Concurrent modification' }
                if ((Get-LinkDigest $item.file) -ne $restore) { throw 'Restore mismatch' }
            } catch { $conflict = $true }
        }
        if ($conflict) { throw 'Reconcile changed shortcuts against the retained backups' }
        throw $failure
    }
    foreach ($item in $items) {
        if ((Get-LinkDigest $item.displaced) -eq $item.before) { [IO.File]::Delete($item.displaced) }
    }
    [pscustomobject]@{ status='VERIFIED'; rolledBack=[bool]$Rollback; desktop='VERIFIED'
        programs='VERIFIED'; receiptSha256=$ReceiptSha256 }
} finally {
    foreach ($stream in $held) { $stream.Dispose() }
    if ($wsh) { [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($wsh) }
    foreach ($item in $items) {
        if ([IO.File]::Exists($item.temp) -and (Get-LinkDigest $item.temp) -eq $item.after) {
            [IO.File]::Delete($item.temp)
        }
    }
}
