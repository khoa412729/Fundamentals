param([Parameter(Mandatory=$true)][string]$OutputDirectory)
$ErrorActionPreference = 'Stop'
$compiler = Join-Path $env:windir 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$dir = New-Item -Force -ItemType Directory -Path $OutputDirectory
$exe = Join-Path $dir.FullName 'ZennyHarness.exe'
$wpf = Join-Path (Split-Path $compiler) 'WPF'
& $compiler /nologo "/r:$wpf\UIAutomationClient.dll" "/r:$wpf\UIAutomationTypes.dll" "/r:$wpf\WindowsBase.dll" /target:winexe "/resource:$PSScriptRoot\Browser.js,Browser.js" /optimize+ /r:System.Windows.Forms.dll /r:System.Drawing.dll /r:System.Web.Extensions.dll "/resource:$PSScriptRoot\..\zenny_status.py,status.py" "/resource:$PSScriptRoot\..\zenny_receipts.py,receipts.py" "/out:$exe" "$PSScriptRoot\Zenny.cs" "$PSScriptRoot\Dashboard.cs" "$PSScriptRoot\Realtime.cs" "$PSScriptRoot\Tiles.cs" "$PSScriptRoot\Feedback.cs" "$PSScriptRoot\TextControl.cs" "$PSScriptRoot\Browser.cs" "$PSScriptRoot\Mcp.cs" "$PSScriptRoot\Gpu.cs" "$PSScriptRoot\Word.cs" "$PSScriptRoot\Excel.cs" "$PSScriptRoot\Office.cs" "$PSScriptRoot\Desktop.cs" "$PSScriptRoot\Dialog.cs" "$PSScriptRoot\Bundle.cs"
if ($LASTEXITCODE) { throw 'Compilation failed' }
Get-FileHash -LiteralPath $exe | Select-Object -ExpandProperty Hash
