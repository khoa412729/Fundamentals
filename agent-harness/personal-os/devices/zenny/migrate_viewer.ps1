# Copy the two reviewed, device-local launcher scripts into a verified sibling
# installation. The only action permitted here is the launcher's -CheckOnly.
param(
    [Parameter(Mandatory=$true)][string]$SourceDirectory,
    [Parameter(Mandatory=$true)][string]$Directory,
    [Parameter(Mandatory=$true)][string]$SourceSha256,
    [Parameter(Mandatory=$true)][string]$ExpectedSha256,
    [Parameter(Mandatory=$true)][string]$LauncherSha256,
    [Parameter(Mandatory=$true)][string]$CheckSha256
)
$ErrorActionPreference = 'Stop'
$launcherName = 'Start-ZennyChild.ps1'
$checkName = 'StartCheck.ps1'
$held = [Collections.Generic.List[IO.FileStream]]::new()
$created = @()
$committed = $false

function Assert-ViewerDirectory([string]$Path) {
    if ($Path -notmatch '\A[A-Za-z]:\\[^:]+\z' -or $Path -match '[ .](\\|$)' -or
        [IO.Path]::GetFullPath($Path) -cne $Path -or [IO.DriveInfo]::new($Path.Substring(0,3)).DriveType -ne 'Fixed') {
        throw 'Use absolute local installation paths'
    }
    while ($Path) {
        $attrs = [IO.File]::GetAttributes($Path)
        if (($attrs -band [IO.FileAttributes]::ReparsePoint) -or !($attrs -band [IO.FileAttributes]::Directory)) {
            throw 'Ordinary local installation directories required'
        }
        $Path = [IO.Path]::GetDirectoryName($Path)
    }
}

function Get-ViewerHash([byte[]]$Bytes) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try { return [BitConverter]::ToString($sha.ComputeHash($Bytes)).Replace('-','') }
    finally { $sha.Dispose() }
}

function Hold-ViewerFile([string]$File, [string]$Pin) {
    $attrs = [IO.File]::GetAttributes($File)
    if ($attrs -band ([IO.FileAttributes]::ReparsePoint -bor [IO.FileAttributes]::Directory)) {
        throw 'Ordinary files required for viewer migration'
    }
    $stream = [IO.File]::OpenRead($File)
    $held.Add($stream)
    if ((Get-FileHash -InputStream $stream -Algorithm SHA256).Hash -ne $Pin) {
        throw 'Viewer file digest mismatch'
    }
}

function Update-ViewerPin([string]$Text, [string]$Old, [string]$New) {
    $hits = [regex]::Matches($Text, "(?<![a-fA-F0-9])$Old(?![a-fA-F0-9])")
    if ($hits.Count -ne 1) { throw 'Expected one exact reviewed digest literal' }
    return $Text.Remove($hits[0].Index, 64).Insert($hits[0].Index, $New)
}

function Invoke-ViewerCheck([string]$File) {
    $tokens = $errors = $null
    $parsed = [Management.Automation.Language.Parser]::ParseFile($File, [ref]$tokens, [ref]$errors)
    $switch = @($parsed.ParamBlock.Parameters | Where-Object {
        $_.Name.VariablePath.UserPath -eq 'CheckOnly' -and $_.StaticType -eq [switch]
    })
    if ($errors.Count -or $switch.Count -ne 1) { throw 'Missing safe CheckOnly switch' }
    $shell = Join-Path ([Environment]::SystemDirectory) 'WindowsPowerShell\v1.0\powershell.exe'
    $info = [Diagnostics.ProcessStartInfo]::new($shell, ('-NoProfile -NonInteractive -File "{0}" -CheckOnly' -f $File))
    $info.WorkingDirectory = $Directory
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    # Windows PowerShell should discover its own system modules under pwsh.
    $info.EnvironmentVariables.Remove('PSModulePath')
    $process = [Diagnostics.Process]::Start($info)
    try {
        $text = $process.StandardOutput.ReadToEndAsync()
        $errors = $process.StandardError.ReadToEndAsync()
        if (!$process.WaitForExit(60000)) {
            $process.Kill()
            $process.WaitForExit()
            throw 'Viewer preflight timed out'
        }
        if ($process.ExitCode -ne 0 -or !$text.Wait(3000) -or !$errors.Wait(3000) -or
            $errors.Result.Trim() -or $text.Result.Trim() -cne 'VERIFIED windowed interpreter, viewer and session package') {
            throw 'Viewer CheckOnly did not confirm the new installation'
        }
    } finally { $process.Dispose() }
}

foreach ($pin in $SourceSha256,$ExpectedSha256,$LauncherSha256,$CheckSha256) {
    if ($pin -notmatch '\A[0-9a-f]{64}\z') { throw 'Four independent SHA-256 pins required' }
}
Assert-ViewerDirectory $SourceDirectory
Assert-ViewerDirectory $Directory
if ($Directory -eq $SourceDirectory -or [IO.Path]::GetDirectoryName($Directory) -ne [IO.Path]::GetDirectoryName($SourceDirectory)) {
    throw 'Use distinct sibling installations'
}
try {
    Hold-ViewerFile (Join-Path $SourceDirectory 'ZennyHarness.exe') $SourceSha256
    Hold-ViewerFile (Join-Path $Directory 'ZennyHarness.exe') $ExpectedSha256
    $check = Join-Path $SourceDirectory $checkName
    $launcher = Join-Path $SourceDirectory $launcherName
    Hold-ViewerFile $check $CheckSha256
    Hold-ViewerFile $launcher $LauncherSha256

    # Latin-1 maps bytes 1:1. Replace only the specified ASCII digests,
    # preserving any UTF-8 BOM, non-ASCII text and original line endings.
    $raw = [Text.Encoding]::GetEncoding(28591)
    $old = $SourceSha256.ToUpperInvariant()
    $new = $ExpectedSha256.ToUpperInvariant()
    $checkText = Update-ViewerPin ($raw.GetString([IO.File]::ReadAllBytes($check))) $old $new
    $checkBytes = $raw.GetBytes($checkText)
    $checkHash = (Get-ViewerHash $checkBytes).ToLowerInvariant()
    $launcherText = Update-ViewerPin ($raw.GetString([IO.File]::ReadAllBytes($launcher))) $old $new
    $launcherText = Update-ViewerPin $launcherText ($CheckSha256.ToLowerInvariant()) $checkHash
    $launcherBytes = $raw.GetBytes($launcherText)
    $launcherHash = Get-ViewerHash $launcherBytes
    $pair = @(
        @{file=(Join-Path $Directory $checkName); bytes=$checkBytes; sha=$checkHash}
        @{file=(Join-Path $Directory $launcherName); bytes=$launcherBytes; sha=$launcherHash}
    )
    # First reject any existing conflict. A matching helper left by an
    # interruption can be reused. Publish the entry point last.
    foreach ($item in $pair) {
        if (Test-Path -LiteralPath $item.file) {
            Hold-ViewerFile $item.file $item.sha
            $item.present = $true
        }
    }
    foreach ($item in $pair) {
        if ($item.present) { continue }
        $temp = Join-Path $Directory ('.viewer-' + [Guid]::NewGuid().ToString('N') + '.tmp')
        $stream = [IO.File]::Open($temp, 'CreateNew', 'Write', 'None')
        try {
            try {
                $stream.Write($item.bytes, 0, $item.bytes.Length)
                $stream.Flush($true)
            } finally { $stream.Dispose() }
            [IO.File]::Move($temp, $item.file)
            $created = @($item) + $created
        } finally { if ([IO.File]::Exists($temp)) { [IO.File]::Delete($temp) } }
        Hold-ViewerFile $item.file $item.sha
    }
    Invoke-ViewerCheck $pair[1].file
    $committed = $true
    [pscustomobject]@{ status='VERIFIED'; checkOnly=$true; created=$created.Count
        launcherSha256=$launcherHash; checkSha256=$checkHash }
} finally {
    foreach ($stream in $held) { $stream.Dispose() }
    if (!$committed) {
        # Never remove an existing setup or a file whose bytes have changed.
        foreach ($item in $created) {
            if ([IO.File]::Exists($item.file) -and
                !([IO.File]::GetAttributes($item.file) -band [IO.FileAttributes]::ReparsePoint) -and
                (Get-FileHash -LiteralPath $item.file).Hash -eq $item.sha) {
                [IO.File]::Delete($item.file)
            }
        }
    }
}
