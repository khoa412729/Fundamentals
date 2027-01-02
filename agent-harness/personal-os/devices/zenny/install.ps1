# Run from a trusted checkout. Build and verify beside the target on the same volume.
param([Parameter(Mandatory=$true)][string]$Directory, [switch]$Rollback,
      [string]$ExpectedSha256, [string]$PythonPath, [string]$PythonSha256, [string]$AgentSha256,
      [switch]$Recover, [string]$RuntimePins, [string]$WorkerId)
$ErrorActionPreference = 'Stop'
if ($WorkerId -and (!$RuntimePins -or $WorkerId -cnotmatch '\A[0-9a-f]{64}\z')) {
    throw 'Dedicated worker requires runtime pins and the exact lowercase package ID'
}
if ($Rollback -and $Recover) { throw 'Choose either -Rollback or -Recover' }
if ($Rollback -and $ExpectedSha256 -notmatch '\A[0-9a-f]{64}\z') {
    throw 'Rollback requires -ExpectedSha256 from the independent installation record'
}
if ($Recover -and $ExpectedSha256 -notmatch '\A[0-9a-f]{64}\z') {
    throw 'Recovery requires -ExpectedSha256 from the independent pre-swap record'
}
if ($ExpectedSha256 -and !$Rollback -and !$Recover) { throw 'ExpectedSha256 is only for rollback or recovery' }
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
function Test-HarnessBinary([string]$Path, [string]$Expected, [string]$Action) {
    # Hold the checked image through launch. Never test an unverified backup.
    $stream = [IO.File]::OpenRead($Path)
    try {
        if ((Get-FileHash -InputStream $stream -Algorithm SHA256).Hash -ne $Expected) {
            throw 'Harness image does not match the expected digest'
        }
        if (!$Action) { return }
        $info = [Diagnostics.ProcessStartInfo]::new($Path, $Action)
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
    } finally { $stream.Dispose() }
}
function Remove-HarnessRecovery {
    $retired = "$live.retired-" + [Guid]::NewGuid().ToString('N')
    [IO.File]::Move($save,$retired)
    try { [IO.File]::Delete($retired) }
    catch [System.IO.IOException] { Write-Warning "Retained prior image until app exits: $retired" }
    catch [System.UnauthorizedAccessException] { Write-Warning "Retained prior image: $retired" }
}
$lock = [IO.File]::Open("$live.install-lock", 'OpenOrCreate', 'ReadWrite', 'None')
$changed = $false
try {
    [void][IO.Directory]::CreateDirectory($stage)
    if (!$Recover -and (Test-Path -LiteralPath $save)) { throw "Inspect interrupted installation at $save" }
    if ($Rollback -and ![IO.File]::Exists($live)) { throw 'No live installation' }
    if ($Rollback -or $Recover) {
        $source = $previous
        if ($Recover) {
            if (![IO.File]::Exists($save)) { throw 'No interrupted installation to recover' }
            foreach ($path in $save,$live) {
                if ((Test-Path -LiteralPath $path) -and
                    ([IO.File]::GetAttributes($path) -band ([IO.FileAttributes]::Directory -bor [IO.FileAttributes]::ReparsePoint))) {
                    throw 'Recovery requires ordinary installation files'
                }
            }
            $source = $save
        }
        [IO.File]::Copy($source, $next)
        $digest = $ExpectedSha256.ToUpperInvariant()
    } else {
        $config = Join-Path $root 'python.path'
        $agent = Join-Path (Split-Path $root -Parent) 'ZennyUniversalAgent\agent.py'
        if ($RuntimePins) {
            $dir = Split-Path $agent -Parent
            if ($WorkerId) { $dir = Join-Path (Split-Path $root -Parent) ("ZennyHarness.Worker-" + $WorkerId) }
            $verified = foreach ($component in 'manifest.json','child-manifest.json','child_backend.py') {
                (Get-FileHash -LiteralPath (Join-Path $dir $component)).Hash
            }
            if (($verified -join ' ') -ne $RuntimePins -or $AgentSha256) { throw 'Device binding mismatch' }
        }
        if ($PythonPath -or $PythonSha256 -or $AgentSha256 -or $RuntimePins -or
            [IO.File]::Exists($config)) {
            if ($PythonPath -notmatch '\A[A-Za-z]:\\[^:]+\z' -or
                $PythonPath -cne [IO.File]::ReadAllText($config).Trim() -or
                $PythonSha256 -ne (Get-FileHash -LiteralPath $PythonPath).Hash -or
                (!$RuntimePins -and $AgentSha256 -ne (Get-FileHash -LiteralPath $agent).Hash)) {
                throw 'Preserving a configured installation requires the reviewed Python path, interpreter digest and runtime or agent pins'
            }
        }
        $digest = & "$PSScriptRoot/build.ps1" $stage -PythonPath $PythonPath -PythonSha256 $PythonSha256 -AgentSha256 $AgentSha256 -RuntimePins $RuntimePins -WorkerId $WorkerId | Select-Object -Last 1
        $notices = Join-Path $root ("notices-" + $digest)
        [void][IO.Directory]::CreateDirectory($notices)
        foreach ($name in 'DeskDive-LICENSE-APACHE.txt','DeskDive-LICENSE-MIT.txt','DeskDive-NOTICE.txt','MiniSkydive-LICENSE.txt','RESEARCH.md','FLIP-LICENSE.txt','DaltonLens-LICENSE.txt') {
            $source = Join-Path $PSScriptRoot $name
            $dest = Join-Path $notices $name
            if (!(Test-Path -LiteralPath $dest)) { [IO.File]::Copy($source,$dest) }
            elseif ((Get-FileHash $source).Hash -ne (Get-FileHash $dest).Hash) {
                throw "Existing attribution differs at $dest"
            }
        }
    }
    # A legacy image can delegate status to the installed Python.
    # Run it only in empty staging. Verify its live location by digest alone.
    $version = Test-HarnessBinary $next $digest 'status'
    $action = if (($Rollback -or $Recover) -and [version]$version -lt [version]'0.20.0') { '' } else { 'native-status' }
    if ($Recover) {
        # Preserve both the marker and any displaced image through verification.
        # On interruption, the next recovery can finish without swapping twice.
        $displaced = $null
        if (![IO.File]::Exists($live)) {
            [IO.File]::Move($next,$live)
        } elseif ((Get-FileHash -LiteralPath $live).Hash -ne $digest) {
            $displaced = "$live.displaced-" + [Guid]::NewGuid().ToString('N')
            Replace-HarnessFile $next $live $displaced
        }
        $restored = Test-HarnessBinary $live $digest $action
        if ($action -and $restored -ne $version) { throw 'Recovery verification failed' }
        Test-HarnessBinary $save $digest ''
        Remove-HarnessRecovery
        return [pscustomobject]@{ version=$version; sha256=$digest; path=$live; displaced=$displaced }
    }
    if ([IO.File]::Exists($live)) {
        if ((Get-FileHash $live).Hash -eq $digest) {
            Test-HarnessBinary $live $digest $action
            return
        }
        Replace-HarnessFile $next $live $save
    } else { [IO.File]::Move($next,$live) }
    $changed = $true
    $verified = Test-HarnessBinary $live $digest $action
    if ($action -and $verified -ne $version) {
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
        Remove-HarnessRecovery
    }
    $changed = $false
    [pscustomobject]@{ version=$version; sha256=$digest; path=$live }
} finally {
    try {
        if ($changed) {
            if ([IO.File]::Exists($save)) { Replace-HarnessFile $save $live (Join-Path $stage 'failed.exe') }
            else { [IO.File]::Move($live,(Join-Path $stage 'failed.exe')) }
        }
        if ([IO.Directory]::Exists($stage)) { Remove-Item -LiteralPath $stage -Recurse -Force }
    } finally { $lock.Dispose() }
}
