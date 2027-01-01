# Test the installed parent-oriented v37 contract without a session or login.
param([Parameter(Mandatory=$true)][string]$Exe)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Web.Extensions
$serializer = New-Object System.Web.Script.Serialization.JavaScriptSerializer
$assembly = [Reflection.Assembly]::LoadFile((Resolve-Path $Exe).Path)
$method = $assembly.GetType('Art').GetMethod('ChildRole',[Reflection.BindingFlags]'Static,NonPublic')
function Test-Role([bool]$Prepare,[int]$Caller,[int]$Worker,[bool]$Accept) {
    $map = $serializer.DeserializeObject(($row|ConvertTo-Json -Depth 8))
    if ($method.Invoke($null,@($map,$Prepare,$Caller,$Worker)) -ne $Accept) {
        throw 'Unexpected child role result'
    }
}
$row=@{status='READY';reasons=@();snapshot=@{live=$true;identity_ok=$true;listener_denied=$true;session=19;
    health=@{parent=5;session=19;state='IDLE'}}}
Test-Role $true 5 19 $true
Test-Role $true 19 19 $false
Test-Role $false 5 19 $false
$row.status='BLOCKED'
$row.reasons=@('IDENTITY_MISMATCH')
$row.snapshot.identity_ok=$false
Test-Role $true 5 19 $false
Test-Role $false 19 19 $true
Test-Role $false 5 19 $false
Test-Role $false 19 17 $false
$row.snapshot.listener_denied=$false
Test-Role $false 19 19 $false
$row.snapshot.listener_denied=$true
$row.snapshot.session=17
Test-Role $false 19 19 $false
$row.snapshot.session=19
foreach ($reason in 'STALE_HEARTBEAT','PENDING_JOB','LEASE_INSUFFICIENT','WORKER_NOT_IDLE','UNKNOWN') {
    $row.reasons=@('IDENTITY_MISMATCH',$reason)
    Test-Role $false 19 19 $false
}
Write-Output 'Child role fixtures passed'
