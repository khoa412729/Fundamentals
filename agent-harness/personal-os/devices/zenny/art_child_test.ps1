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
$nested = $assembly.GetType('Art').GetMethod('NestedView',[Reflection.BindingFlags]'Static,NonPublic')
function Test-ChildView([bool]$Accept) {
    $state = $serializer.DeserializeObject(($row|ConvertTo-Json -Depth 8))
    $hostInfo = $serializer.DeserializeObject(($viewer|ConvertTo-Json -Depth 8))
    if ($nested.Invoke($null,@($state,19,19,$hostInfo)) -ne $Accept) { throw 'Unexpected nested session view' }
}
$row.snapshot.session=$null
$row.snapshot.live=$false
$row.snapshot.pending_jobs=0
$row.snapshot.unresolved_current_jobs=0
$row.snapshot.host_status='READY'
$row.reasons=@('SESSION_NOT_LIVE','IDENTITY_MISMATCH')
$viewer=@{parent=5;child_session_id=19;status='READY';active=$true;phase='background';phase_applied=$true;
          login_event=$true;connected_event=$true}
Test-ChildView $true
foreach ($field in 'active','phase_applied','login_event','connected_event') {
    $viewer[$field]=$false
    Test-ChildView $false
    $viewer[$field]=$true
}
$viewer.child_session_id=18
Test-ChildView $false
$viewer.child_session_id=19
$row.snapshot.pending_jobs=1
Test-ChildView $false
$row.snapshot.pending_jobs=0
$row.reasons+='STALE_HEARTBEAT'
Test-ChildView $false
Write-Output 'Nested session fixtures passed'
