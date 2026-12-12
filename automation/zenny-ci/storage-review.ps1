param([switch]$SelfTest)
$ErrorActionPreference = 'Stop'
function Get-StorageReview([double]$Size,[double]$Free) {
    if ($Size -le 0 -or $Free -lt 0 -or $Free -gt $Size) { return 'UNKNOWN' }
    $pct = 100 * $Free / $Size
    if ($pct -lt 10 -or $Free -lt 10GB) { return 'CRITICAL_REVIEW' }
    if ($pct -lt 20 -or $Free -lt 20GB) { return 'REVIEW' }
    return 'ROUTINE'
}
if ($SelfTest) {
    $cases = @(
        @(100GB,5GB,'CRITICAL_REVIEW'), @(100GB,15GB,'REVIEW'),
        @(100GB,30GB,'ROUTINE'), @(0,0,'UNKNOWN'),
        @(100GB,-1,'UNKNOWN'), @(100GB,101GB,'UNKNOWN'),
        @(50GB,10GB,'REVIEW'), @(200GB,40GB,'ROUTINE')
    )
    $passed = 0
    foreach ($case in $cases) {
        if ((Get-StorageReview $case[0] $case[1]) -ne $case[2]) { throw 'Storage fixture failed' }
        $passed++
    }
    [pscustomobject]@{passed=$passed;total=$cases.Count} | ConvertTo-Json -Compress
    return
}
$drives = @(Get-CimInstance -ClassName Win32_LogicalDisk -Filter 'DriveType=3')
if ($drives.Count -eq 0) { throw 'No fixed local drives returned' }
$result = foreach ($drive in $drives) {
    $size = [double]$drive.Size; $free = [double]$drive.FreeSpace
    $state = if ($null -eq $drive.Size -or $null -eq $drive.FreeSpace) {'UNKNOWN'} else {Get-StorageReview $size $free}
    [pscustomobject]@{
        Drive = $drive.DeviceID
        FreeGiB = [math]::Round($free / 1GB,2)
        FreePct = if ($size -gt 0 -and $state -ne 'UNKNOWN') {[math]::Round(100*$free/$size,2)} else {$null}
        Review = $state
        Action = 'Report only; no cleanup authorization'
    }
}
ConvertTo-Json -InputObject @($result) -Compress
