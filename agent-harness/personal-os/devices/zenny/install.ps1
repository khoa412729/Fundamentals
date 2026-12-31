# Run from a trusted checkout. Build and verify beside the target on the same volume.
param([Parameter(Mandatory=$true)][string]$Directory, [switch]$Rollback)
$ErrorActionPreference = 'Stop'
$root = (New-Item -Force -ItemType Directory -Path $Directory).FullName
$live = Join-Path $root 'ZennyHarness.exe'
$previous = "$live.previous"
$stage = Join-Path $root ([Guid]::NewGuid().ToString('N'))
$next = Join-Path $stage 'ZennyHarness.exe'
$save = "$live.recovery"
# A just-exited status probe or scanner may still hold an image section.
# Retry only sharing violations while the source and destination are intact.
function Replace-HarnessFile([string]$Source, [string]$Destination, [string]$Backup) {
    for ($attempt = 0; ; $attempt++) {
        try {
            [IO.File]::Replace($Source,$Destination,$Backup)
            return
        } catch {
            $cause = $_.Exception.GetBaseException()
            if (($cause.HResult -band 65535) -ne 32 -or $attempt -ge 5 -or
                [IO.File]::Exists($Backup) -or ![IO.File]::Exists($Source) -or
                ![IO.File]::Exists($Destination)) { throw }
            Start-Sleep -Milliseconds (100 * ($attempt + 1))
        }
    }
}
function Test-HarnessBinary([string]$Path) {
    $info = [Diagnostics.ProcessStartInfo]::new($Path, 'status')
    $info.UseShellExecute = $false
    $info.RedirectStandardOutput = $true
    $p = [Diagnostics.Process]::Start($info)
    try {
        $read = $p.StandardOutput.ReadToEndAsync()
        if (!$p.WaitForExit(30000)) { $p.Kill(); throw 'Status timed out' }
        $status = $read.Result | ConvertFrom-Json
        if ($p.ExitCode -or !$status.nativeCopy -or !$status.version) { throw 'Status failed' }
        return $status.version
    } finally { $p.Dispose() }
}
[void][IO.Directory]::CreateDirectory($stage)
$lock = [IO.File]::Open("$live.install-lock", 'OpenOrCreate', 'ReadWrite', 'None')
$changed = $false
try {
    if (Test-Path -LiteralPath $save) { throw "Inspect interrupted installation at $save" }
    if ($Rollback -and ![IO.File]::Exists($live)) { throw 'No live installation' }
    if ($Rollback) {
        [IO.File]::Copy($previous, $next)
    } else {
        $null = & "$PSScriptRoot/build.ps1" $stage
        $notices = Join-Path $root ("notices-" + (Get-FileHash $next).Hash)
        [void][IO.Directory]::CreateDirectory($notices)
        foreach ($name in 'DeskDive-LICENSE-APACHE.txt','DeskDive-LICENSE-MIT.txt','DeskDive-NOTICE.txt','MiniSkydive-LICENSE.txt','RESEARCH.md') {
            $source = Join-Path $PSScriptRoot $name
            $dest = Join-Path $notices $name
            if (!(Test-Path -LiteralPath $dest)) { [IO.File]::Copy($source,$dest) }
            elseif ((Get-FileHash $source).Hash -ne (Get-FileHash $dest).Hash) {
                throw "Existing attribution differs at $dest"
            }
        }
    }
    $version = Test-HarnessBinary $next
    $digest = (Get-FileHash $next).Hash
    if ([IO.File]::Exists($live)) {
        if ((Get-FileHash $live).Hash -eq $digest) {
            Test-HarnessBinary $live
            return
        }
        Replace-HarnessFile $next $live $save
    } else { [IO.File]::Move($next,$live) }
    $changed = $true
    if ((Get-FileHash $live).Hash -ne $digest -or (Test-HarnessBinary $live) -ne $version) {
        throw 'Installed verification failed'
    }
    if ([IO.File]::Exists($save)) {
        # A running dashboard can keep the old image mapped. ReplaceFile
        # needs write access to its source, so promote a verified copy.
        $copy = Join-Path $stage 'prior.exe'
        [IO.File]::Copy($save,$copy)
        if ((Get-FileHash $copy).Hash -ne (Get-FileHash $save).Hash) { throw 'Backup mismatch' }
        if ([IO.File]::Exists($previous)) { Replace-HarnessFile $copy $previous (Join-Path $stage 'expired.exe') }
        else { [IO.File]::Move($copy,$previous) }
        # Both live and rollback are committed. Never undo them for cleanup.
        $changed = $false
        $retired = "$live.retired-" + [Guid]::NewGuid().ToString('N')
        [IO.File]::Move($save,$retired)
        try { [IO.File]::Delete($retired) }
        catch [System.IO.IOException] { Write-Warning "Retained prior image until app exits: $retired" }
        catch [System.UnauthorizedAccessException] { Write-Warning "Retained prior image: $retired" }
    }
    $changed = $false
    [pscustomobject]@{ version=$version; sha256=$digest; path=$live }
} finally {
    try {
    if ($changed) {
        if ([IO.File]::Exists($save)) { Replace-HarnessFile $save $live (Join-Path $stage 'failed.exe') }
        else { [IO.File]::Move($live,(Join-Path $stage 'failed.exe')) }
    }
    Remove-Item -LiteralPath $stage -Recurse -Force
    } finally { $lock.Dispose() }
}
