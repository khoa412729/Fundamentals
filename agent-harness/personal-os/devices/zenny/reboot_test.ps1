# Run manually from a trusted checkout on Zenny. Use the same private test
# directory and independently pinned EXE for both calls. No restart or login
# action is performed. Use a separate directory for a same-boot practice run.
#
# $state = & ./reboot_test.ps1 -Mode Prepare -Exe $exe -Directory $dir -ExpectedSha256 $pin
# & ./reboot_test.ps1 -Mode Verify -Exe $exe -Directory $dir -ExpectedSha256 $pin -CheckpointSha256 $state.checkpointSha256
param(
    [Parameter(Mandatory=$true)][ValidateSet('Prepare','Verify')][string]$Mode,
    [Parameter(Mandatory=$true)][string]$Exe,
    [Parameter(Mandatory=$true)][string]$Directory,
    [Parameter(Mandatory=$true)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ExpectedSha256,
    [ValidatePattern('^[0-9a-fA-F]{64}$')][string]$CheckpointSha256,
    [switch]$Practice
)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
if ($Mode -eq 'Prepare' -and ($Practice -or $CheckpointSha256)) {
    throw 'Practice and the checkpoint pin apply only to Verify'
}

function Get-ReportIdentity([string]$Name) {
    $item = Get-Item -LiteralPath (Join-Path $root $Name) -Force
    if ($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'Expected an ordinary report file'
    }
    $hash = (Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash
    return "$hash/$($item.LastWriteTimeUtc.Ticks)"
}

function Invoke-ReportStep([string]$Operation, [int]$ExpectedExit) {
    $reply = & $binary $Operation $source $root $sourceHash office | Out-String
    if ($LASTEXITCODE -ne $ExpectedExit) { throw "Unexpected exit from $Operation. Inspect before retrying." }
    return ($reply | ConvertFrom-Json)
}

function Assert-ReportPreserved {
    foreach ($name in $prior) {
        if ((Get-ReportIdentity $name) -ne $record.files.$name) { throw 'Existing report bytes or write time changed' }
    }
}

function Assert-WorkbookMissing {
    foreach ($name in 'report.xlsx','report.xlsx.sha256','pending-report.xlsx') {
        if (Test-Path -LiteralPath (Join-Path $root $name)) { throw 'Unexpected workbook or checkpoint. Inspect before retrying.' }
    }
    $row = Invoke-ReportStep 'inspect-bundle' 1
    if ($row.status -ne 'RECONCILE' -or $row.pdf -ne 'MATCH' -or $row.docx -ne 'MATCH' -or $row.xlsx -ne 'MISSING') {
        throw 'Expected only the workbook to be missing'
    }
}

$binary = (Get-Item -LiteralPath $Exe).FullName
$image = [IO.File]::OpenRead($binary)
try {
    if ((Get-FileHash -InputStream $image -Algorithm SHA256).Hash -ne $ExpectedSha256) {
        throw 'Harness digest mismatch'
    }
    $boot = (Get-CimInstance -ClassName Win32_OperatingSystem -Property LastBootUpTime).LastBootUpTime
    if ($boot -isnot [datetime] -or $boot.ToUniversalTime() -gt [datetime]::UtcNow) {
        throw 'Windows boot time is unavailable or inconsistent'
    }
    $bootTicks = $boot.ToUniversalTime().Ticks
    if ($Mode -eq 'Prepare' -and !(Test-Path -LiteralPath $Directory)) {
        [void](New-Item -ItemType Directory -Path $Directory)
    }
    $folder = Get-Item -LiteralPath $Directory -Force
    if (!$folder.PSIsContainer -or ($folder.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'Use a private, ordinary directory'
    }
    $root = $folder.FullName
    $source = Join-Path $root 'fixture.tsv'
    $book = Join-Path $root 'report.xlsx'
    $checkpoint = Join-Path $root 'reboot.json'
    $prior = 'fixture.tsv','preserved.bin','intent.txt','report.html','report.pdf','report.docx','report.pdf.sha256','report.docx.sha256'
    if ($Mode -eq 'Prepare') {
        if (Get-ChildItem -LiteralPath $root -Force) { throw 'Prepare requires an empty directory' }
        [IO.File]::WriteAllText($source, "Lesson`tCount`nReading`t12`nWriting`t14")
        $sourceHash = (Get-FileHash -LiteralPath $source).Hash.ToLowerInvariant()
        [IO.File]::WriteAllText($book, 'synthetic foreign output')
        $placeholder = Get-ReportIdentity 'report.xlsx'
        $first = Invoke-ReportStep 'bundle' 1
        if ($first.status -ne 'RECONCILE' -or $first.xlsx -ne 'RECONCILE' -or
            $first.pdf -ne 'PUBLISHED' -or $first.docx -ne 'PUBLISHED' -or
            (Get-ReportIdentity 'report.xlsx') -ne $placeholder) {
            throw 'Expected preserved foreign output after publishing PDF and Word'
        }
        [IO.File]::Move($book, (Join-Path $root 'preserved.bin'))
        Assert-WorkbookMissing
        $saved = @{}
        foreach ($name in $prior) { $saved[$name] = Get-ReportIdentity $name }
        $record = @{ boot = "$bootTicks"; prepared = "$([datetime]::UtcNow.Ticks)"
                     exe = $ExpectedSha256; files = $saved }
        [IO.File]::WriteAllText($checkpoint, ($record | ConvertTo-Json -Compress))
        return [pscustomobject]@{ status = 'PENDING_RESTART'; xlsx = 'MISSING'
            checkpointSha256 = (Get-FileHash -LiteralPath $checkpoint).Hash }
    }

    $statePin = (Get-ReportIdentity 'reboot.json').Split('/')[0]
    if (!$CheckpointSha256 -or $statePin -ne $CheckpointSha256) { throw 'Checkpoint digest mismatch' }
    $record = [IO.File]::ReadAllText($checkpoint) | ConvertFrom-Json
    if ($record.exe -ne $ExpectedSha256 -or [long]$record.boot -le 0 -or
        [long]$record.prepared -lt [long]$record.boot) { throw 'Inconsistent checkpoint' }
    $changed = $bootTicks -gt [long]$record.prepared
    if ($Practice) {
        if ($bootTicks -ne [long]$record.boot) { throw 'Practice requires the original Windows boot' }
        $label = 'PRACTICE_SAME_BOOT'
    } else {
        if (!$changed) { throw 'No Windows boot after preparation. Left the pending report untouched.' }
        $label = 'REBOOT_VERIFIED'
    }
    Assert-ReportPreserved
    $sourceHash = (Get-FileHash -LiteralPath $source).Hash.ToLowerInvariant()
    Assert-WorkbookMissing
    $resumed = Invoke-ReportStep 'bundle' 0
    if ($resumed.status -ne 'VERIFIED' -or $resumed.pdf -ne 'MATCH' -or
        $resumed.docx -ne 'MATCH' -or $resumed.xlsx -ne 'PUBLISHED') { throw 'Unexpected resume result' }
    $final = Invoke-ReportStep 'inspect-bundle' 0
    if ($final.status -ne 'VERIFIED' -or $final.html -ne 'MATCH' -or $final.pdf -ne 'MATCH' -or
        $final.docx -ne 'MATCH' -or $final.xlsx -ne 'MATCH' -or
        (Get-FileHash -LiteralPath $book).Hash -ne [IO.File]::ReadAllText("$book.sha256")) {
        throw 'Final report verification failed'
    }
    Assert-ReportPreserved
    [pscustomobject]@{ status = $label; newBoot = $changed; priorFilesUnchanged = $true
                       pdf = $resumed.pdf; docx = $resumed.docx; xlsx = $resumed.xlsx }
} finally {
    $image.Dispose()
}
