param(
    [Parameter(Mandatory)][string]$OutputDir,
    [Parameter(Mandatory)][string]$Inkscape,
    [Parameter(Mandatory)][string]$Blender,
    [Parameter(Mandatory)][string]$Godot,
    [string]$Spec = "$PSScriptRoot\dock.json"
)
$ErrorActionPreference = 'Stop'
function Assert-StudyStep([string]$Label) {
    if ($LASTEXITCODE -ne 0) { throw "$Label failed ($LASTEXITCODE)" }
}
$dest = [IO.Path]::GetFullPath($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDir))
if (Test-Path -LiteralPath $dest) { throw "Choose an unused output folder: $dest" }
& node "$PSScriptRoot\study.cjs" $Spec $dest
Assert-StudyStep 'Layout'
& $Inkscape "$dest\actor.svg" -w 512 -o "$dest\actor.png"
Assert-StudyStep 'Actor'
& $Inkscape "$dest\silhouette.svg" -w 64 -o "$dest\small.png"
Assert-StudyStep 'Silhouette'
& $Blender -b --factory-startup --python-exit-code 1 -P "$PSScriptRoot\light.py" -- $dest
Assert-StudyStep 'Model'
foreach ($file in 'study.gd','study.tscn','impact.gd','project.godot') {
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot $file) -Destination $dest
}
& $Godot --path $dest --quit-after 30 -- --capture
Assert-StudyStep 'Capture'
foreach ($file in 'actor.png','small.png','light.png','study.blend','idle.png','impact.png','rebound.png') {
    if ((Get-Item -LiteralPath (Join-Path $dest $file)).Length -eq 0) { throw "Empty output: $file" }
}
if ((Get-FileHash "$dest\idle.png").Hash -eq (Get-FileHash "$dest\impact.png").Hash) {
    throw 'No visible change at contact'
}
Write-Output $dest
