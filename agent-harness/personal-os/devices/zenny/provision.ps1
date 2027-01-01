# From a trusted checkout, install into a NEW local directory beside the
# dedicated worker. SourceExe + ExpectedSha256 select an existing installation.
# Without a source, supply PythonPath, PythonSha256, WorkerId and RuntimePins.
# No download, worker startup, session migration or in-place replacement.
[CmdletBinding(DefaultParameterSetName='Upgrade')]
param(
    [Parameter(Mandatory=$true)][string]$Directory,
    [Parameter(ParameterSetName='Upgrade',Mandatory=$true)][string]$SourceExe,
    [Parameter(ParameterSetName='Upgrade',Mandatory=$true)][string]$ExpectedSha256,
    [Parameter(ParameterSetName='Bootstrap',Mandatory=$true)][string]$PythonPath,
    [Parameter(ParameterSetName='Bootstrap',Mandatory=$true)][string]$PythonSha256,
    [Parameter(ParameterSetName='Bootstrap',Mandatory=$true)][string]$WorkerId,
    [Parameter(ParameterSetName='Bootstrap',Mandatory=$true)][string]$RuntimePins
)
$ErrorActionPreference = 'Stop'
$upgrade = $PSCmdlet.ParameterSetName -eq 'Upgrade'

function Assert-LocalItem([string]$Path, [bool]$Folder, [string]$Label) {
    if ($Path -notmatch '\A[A-Za-z]:\\[^:]+\z' -or $Path -match '[ .](\\|$)' -or
        [IO.Path]::GetFullPath($Path) -cne $Path -or
        [IO.DriveInfo]::new($Path.Substring(0,3)).DriveType -ne 'Fixed') {
        throw "$Label requires an absolute local path"
    }
    $part = $Path
    while ($part) {
        try { $attrs = [IO.File]::GetAttributes($part) }
        catch { throw "$Label missing or inaccessible" }
        if (($attrs -band [IO.FileAttributes]::ReparsePoint) -or
            [bool]($attrs -band [IO.FileAttributes]::Directory) -ne $Folder) {
            throw "$Label requires ordinary files and directories"
        }
        $part = [IO.Path]::GetDirectoryName($part)
        $Folder = $true
    }
}

# Inspect only the caller-pinned image, without loading any of its code.
# Windows PowerShell supports reflection-only loading even when called from pwsh.
function Read-PriorPins {
    $program = {
        $ErrorActionPreference = 'Stop'
        $path = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String([Console]::In.ReadToEnd()))
        $assembly = [Reflection.Assembly]::ReflectionOnlyLoad([IO.File]::ReadAllBytes($path))
        $data = $assembly.GetManifestResourceStream('diagnostics.pins')
        if (!$data) { exit 1 }
        $reader = [IO.StreamReader]::new($data)
        try { $reader.ReadToEnd() } finally { $reader.Dispose() }
    }
    $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($program.ToString()))
    $path64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($SourceExe))
    $binding = $path64 | & $shell -NoProfile -NonInteractive -EncodedCommand $encoded
    if ($LASTEXITCODE -or $binding -cnotmatch '\A[a-f0-9]{64}( [a-f0-9]{64}){5}\z') {
        throw 'Expected a dedicated Harness image with six runtime pins'
    }
    $binding.Split(' ')
}

function Invoke-ProvisionAudit([string[]]$Options) {
    $result = & $PythonPath -I -B -S -X utf8 "$PSScriptRoot/provision_audit.py" @Options
    if (!$result) { throw 'Cannot run the isolated Python provisioning check' }
    $row = $result | ConvertFrom-Json
    if ($LASTEXITCODE -or $row.status -ne 'VERIFIED') { throw "Provisioning failed at $($row.phase) ($($row.error))" }
    return $row
}

$shell = Join-Path ([Environment]::SystemDirectory) 'WindowsPowerShell\v1.0\powershell.exe'
$compiler = Join-Path $env:windir 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (![IO.File]::Exists($shell) -or ![IO.File]::Exists($compiler)) {
    throw 'Requires Windows PowerShell and the 64-bit .NET Framework 4 compiler'
}
$parent = [IO.Path]::GetDirectoryName($Directory)
Assert-LocalItem $parent $true 'Destination parent'
if ([IO.Path]::GetFullPath($Directory) -cne $Directory -or
    [IO.Path]::GetFileName($Directory) -notmatch '\A[^\\/:*?"<>|]+(?<![ .])\z') {
    throw 'Use an absolute path to a new sibling directory'
}
if (Test-Path -LiteralPath $Directory) { throw 'Destination already exists. Use a fresh sibling directory' }
$stage = Join-Path $parent ('.zh-provision-' + [Guid]::NewGuid().ToString('N'))
$owned = $false
$prior = $python = $null
try {
    if ($upgrade) {
        Assert-LocalItem $SourceExe $false 'Prior image'
        $prior = [IO.File]::OpenRead($SourceExe)
        if ($ExpectedSha256 -notmatch '\A[a-f0-9]{64}\z' -or
            (Get-FileHash -InputStream $prior -Algorithm SHA256).Hash -ne $ExpectedSha256) {
            throw 'Prior image digest mismatch'
        }
        $pins = Read-PriorPins
        $config = Join-Path ([IO.Path]::GetDirectoryName($SourceExe)) 'python.path'
        Assert-LocalItem $config $false 'Prior python.path'
        $PythonPath = [IO.File]::ReadAllText($config).Trim()
        $hash = [Security.Cryptography.SHA256]::Create()
        try { $pathHash = [BitConverter]::ToString($hash.ComputeHash([Text.Encoding]::UTF8.GetBytes($PythonPath))).Replace('-','') }
        finally { $hash.Dispose() }
        if ($pathHash -ne $pins[0]) { throw 'Prior interpreter path drift' }
        $PythonSha256 = $pins[1]
        $RuntimePins = $pins[2..4] -join ' '
        $WorkerId = $pins[5]
    }
    Assert-LocalItem $PythonPath $false 'Python interpreter'
    $python = [IO.File]::OpenRead($PythonPath)
    if ($PythonSha256 -notmatch '\A[a-f0-9]{64}\z' -or
        (Get-FileHash -InputStream $python -Algorithm SHA256).Hash -ne $PythonSha256) {
        throw 'Interpreter digest mismatch'
    }
    if ($WorkerId -cnotmatch '\A[a-f0-9]{64}\z' -or $RuntimePins -notmatch '\A[a-f0-9]{64}( [a-f0-9]{64}){2}\z') {
        throw 'Expected a dedicated worker ID and three runtime pins'
    }
    $options = @($stage, $WorkerId, $PythonPath, $PythonSha256) + $RuntimePins.Split(' ')
    if ($upgrade) { $options += @('--prior', $SourceExe, $ExpectedSha256) }
    $check = Invoke-ProvisionAudit $options
    New-Item -ItemType Directory -Path $stage | Out-Null
    $owned = $true
    [IO.File]::WriteAllText((Join-Path $stage 'python.path'), $PythonPath, [Text.UTF8Encoding]::new($false))
    $built = & "$PSScriptRoot/install.ps1" -Directory $stage -PythonPath $PythonPath -PythonSha256 $PythonSha256 -RuntimePins $RuntimePins -WorkerId $WorkerId
    if (!$built.version -or $built.sha256 -notmatch '\A[a-f0-9]{64}\z') { throw 'Missing installation receipt' }
    $checked = Invoke-ProvisionAudit ($options + @('--installed', $built.sha256, $built.version))
    # Directory.Move refuses an existing destination even when it is empty.
    [IO.Directory]::Move($stage, $Directory)
    $owned = $false
    [pscustomobject]@{ status='VERIFIED'; version=$built.version; sha256=$built.sha256
        previous=$ExpectedSha256; previousVersion=$checked.previousVersion; rollback=$checked.rollback
        runtime='DEDICATED'; worker='NOT_QUERIED'; dependencies=$checked.dependencies }
} finally {
    if ($python) { $python.Dispose() }
    if ($prior) { $prior.Dispose() }
    if ($owned) { Remove-Item -LiteralPath $stage -Recurse -Force }
}
