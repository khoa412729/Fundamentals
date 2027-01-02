param([Parameter(Mandatory=$true)][string]$OutputDirectory,
      [string]$PythonPath, [string]$PythonSha256, [string]$AgentSha256, [string]$RuntimePins, [string]$WorkerId)
$ErrorActionPreference = 'Stop'
if ($WorkerId -and (!$RuntimePins -or $WorkerId -cnotmatch '\A[0-9a-f]{64}\z')) {
    throw 'Dedicated worker requires runtime pins and the exact lowercase package ID'
}
$compiler = Join-Path $env:windir 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$dir = New-Item -Force -ItemType Directory -Path $OutputDirectory
$exe = Join-Path $dir.FullName 'ZennyHarness.exe'
$wpf = Join-Path (Split-Path $compiler) 'WPF'
$resources = @('art_plan.py','art_krita.py','art_retarget.py','art_speech.py','art_blender.py','art_physical.py','art_play.py','art_direction.py','art_project.py','art_assets.py','art_audacity.py','art_media.py','art_paint.py','art_edit.py','art_production.py','art_archive.py','art_critique.py','art_compare.py','art_flip.py','art_material.py','art_vector.py','art_video.py','art_surface.py','art_preview.py') | ForEach-Object { "/resource:$PSScriptRoot\$_,$_" }
foreach ($topic in 'direction','painting','form','assets','layout','landscape','figures','materials','production','critique','archive','cuts','derivatives','comparison','taste') {
    $resources += "/resource:$PSScriptRoot\technique\$topic.md,guide-$topic"
}
$resources += "/resource:$PSScriptRoot\ART-PLAY.md,guide-play"
foreach ($name in 'harbor.gd','harbor.tscn','harbor_test.gd','flight.gd','flight.tscn','flight_test.gd','project.godot','sky.gdshader','index.html','viewer.js') {
    $resources += "/resource:$PSScriptRoot\play_study\$name,play-$name"
}
$resources += "/resource:$PSScriptRoot\..\interaction-guide.md,interaction-guide.md"
foreach ($doc in 'interaction.md','app-cards.md') {
    $resources += "/resource:$PSScriptRoot\..\references\$doc,$doc"
}
if ($PythonPath -or $PythonSha256 -or $AgentSha256 -or $RuntimePins) {
    if ($RuntimePins) {
        if ($AgentSha256 -or $RuntimePins -notmatch '\A[0-9a-f]{64}( [0-9a-f]{64}){2}\z') {
            throw 'Provide exactly three independent runtime pins instead of the legacy pin'
        }
        $bindingPins = $RuntimePins
        if ($WorkerId) { $bindingPins += " $WorkerId" }
    } else {
        if ($AgentSha256 -notmatch '\A[0-9a-f]{64}\z') { throw 'Agent pin missing' }
        $bindingPins = $AgentSha256
    }
    if ($PythonPath -notmatch '\A[A-Za-z]:\\[^:]+\z' -or [IO.Path]::GetFullPath($PythonPath) -cne $PythonPath -or
        $PythonSha256 -notmatch '\A[0-9a-f]{64}\z') {
        throw 'Diagnostics require a canonical local interpreter path and reviewed SHA-256 pins'
    }
    $sha = [Security.Cryptography.SHA256]::Create()
    try { $pathPin = [BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($PythonPath))).Replace('-', '') }
    finally { $sha.Dispose() }
    $binding = Join-Path $dir.FullName 'diagnostics.pins'
    [IO.File]::WriteAllText($binding, "$pathPin $PythonSha256 $bindingPins".ToLowerInvariant())
    $resources += "/resource:$binding,diagnostics.pins"
}
$resources += "/resource:$PSScriptRoot\material_start.tscn,material_start.tscn"
$resources += "/resource:$PSScriptRoot\Workspace.xaml,Workspace.xaml"
foreach ($study in '01.json','physical_paint.json','arm.json','flight.json','values.json','alloy.json','pilot.json','gantry.json','quay.json','brush.json','viewer.json','wet.json','glaze.json','focus.json','grade.json','courier.json','damper.json','signal.json','harbor.json') {
    $resources += "/resource:$PSScriptRoot\studies\$study,$study"
}
$resources += "/resource:$PSScriptRoot\studies\flight_mix.json,flight_mix.json"
$xaml = Join-Path $wpf "System.Xaml.dll"
if (!(Test-Path $xaml)) { $xaml = "System.Xaml.dll" }
& $compiler @resources /codepage:65001 "/win32icon:$PSScriptRoot\Pearl.ico" "/resource:$PSScriptRoot\Pearl.ico,Pearl.ico" "/r:$xaml" "/r:$wpf\PresentationFramework.dll" "/r:$wpf\PresentationCore.dll" /nologo "/resource:$PSScriptRoot\portable_handoff.py,handoff.py" "/r:$wpf\UIAutomationClient.dll" "/r:$wpf\UIAutomationTypes.dll" "/r:$wpf\WindowsBase.dll" /target:winexe "/resource:$PSScriptRoot\Browser.js,Browser.js" "/resource:$PSScriptRoot\Sensitive.cjs,Sensitive.cjs" /optimize+ /r:System.Windows.Forms.dll /r:System.Drawing.dll /r:System.Web.Extensions.dll "/resource:$PSScriptRoot\..\zenny_status.py,status.py" "/resource:$PSScriptRoot\..\zenny_receipts.py,receipts.py" "/out:$exe" "$PSScriptRoot\Zenny.cs" "$PSScriptRoot\Art.cs" "$PSScriptRoot\ArtProject.cs" "$PSScriptRoot\ArtEdit.cs" "$PSScriptRoot\ArtProduction.cs" "$PSScriptRoot\MaterialMaker.cs" "$PSScriptRoot\ArtDesktop.cs" "$PSScriptRoot\ArtDialog.cs" "$PSScriptRoot\ArtPaint.cs" "$PSScriptRoot\ArtReview.cs" "$PSScriptRoot\Device.cs" "$PSScriptRoot\WorkerEnvironment.cs" "$PSScriptRoot\BoundTask.cs" "$PSScriptRoot\Dashboard.cs" "$PSScriptRoot\Realtime.cs" "$PSScriptRoot\Tiles.cs" "$PSScriptRoot\Feedback.cs" "$PSScriptRoot\TextControl.cs" "$PSScriptRoot\Browser.cs" "$PSScriptRoot\Mcp.cs" "$PSScriptRoot\Gpu.cs" "$PSScriptRoot\Word.cs" "$PSScriptRoot\TextDocument.cs" "$PSScriptRoot\Excel.cs" "$PSScriptRoot\Spreadsheet.cs" "$PSScriptRoot\Office.cs" "$PSScriptRoot\Desktop.cs" "$PSScriptRoot\Dialog.cs" "$PSScriptRoot\Bundle.cs" "$PSScriptRoot\Workspace.cs" "$PSScriptRoot\WorkspaceTheme.cs" "$PSScriptRoot\WorkspaceOverview.cs" "$PSScriptRoot\WorkspaceIndex.cs" "$PSScriptRoot\WorkspaceJobs.cs" "$PSScriptRoot\WorkspaceTools.cs" "$PSScriptRoot\WorkspaceArt.cs"
if ($LASTEXITCODE) { throw 'Compilation failed' }
Get-FileHash -LiteralPath $exe | Select-Object -ExpandProperty Hash
