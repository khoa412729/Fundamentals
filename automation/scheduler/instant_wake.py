"""ACC Instant Wake: existing authenticated Chrome editor, semantic UIA only.
No new service, scheduler, OAuth, token, browser profile, or input injection.
A click is a submission receipt, not proof of a completed ACC task.
"""
import argparse,json,subprocess,sys
from datetime import datetime,timezone
URL='https://script.google.com/home/projects/1AIV9mrDS4aVcRz1PmyAqjVz6S-WI6pqSmwii9X_8v9zmMwDjAoIE5Hfs/edit'
PS=r'''
$ErrorActionPreference='Stop'
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
Add-Type -TypeDefinition 'using System; using System.Runtime.InteropServices; public static class AccDesktop { [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow(); [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h,out uint p); }'
$foregroundPid=0
[void][AccDesktop]::GetWindowThreadProcessId([AccDesktop]::GetForegroundWindow(),[ref]$foregroundPid)
if(!$foregroundPid -or (Get-Process -Id $foregroundPid -ErrorAction Stop).ProcessName -eq 'LockApp'){throw 'Desktop locked or unavailable'}
function nodes($root){$root.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition)}
function exact($root,$name,$type){@((nodes $root)|Where-Object {$_.Current.Name -eq $name -and $_.Current.ControlType.ProgrammaticName -eq ('ControlType.'+$type)})}
function locateEditor {
 $root=[System.Windows.Automation.AutomationElement]::RootElement
 $windows=$root.FindAll([System.Windows.Automation.TreeScope]::Children,[System.Windows.Automation.Condition]::TrueCondition)
 foreach($w in $windows){
  if($w.Current.Name -notlike '*ACC Production*Apps Script*Google Chrome*'){continue}
  $addresses=@((nodes $w)|Where-Object {$_.Current.AutomationId -eq 'view_1012' -and $_.Current.ControlType.ProgrammaticName -eq 'ControlType.Edit'})
  if($addresses.Count -ne 1){continue}
  $v=$addresses[0].GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).Current.Value
  if($v -eq 'TARGET_URL' -or $v -eq 'TARGET_URL_SHORT'){,$w}
 }
}
$matches=@(locateEditor)
if($matches.Count -eq 0){
 if('MODE' -eq 'status'){'{"status":"EDITOR_NOT_OPEN","invoked":false}';exit}
 $p=Get-Process chrome -ErrorAction Stop|Where-Object {$_.MainWindowHandle -ne 0}|Select-Object -First 1
 if(!$p){throw 'Chrome not available'}
 Start-Process -FilePath $p.Path -ArgumentList '--new-window','TARGET_URL'
 # Wait for the newly opened editor; never send input or Run to a different page.
 $until=[DateTime]::UtcNow.AddSeconds(35)
 do {Start-Sleep -Milliseconds 300;$matches=@(locateEditor)} while($matches.Count -eq 0 -and [DateTime]::UtcNow -lt $until)
}
if($matches.Count -ne 1){throw 'ACC editor absent or ambiguous'}
$w=$matches[0]
$btns=@((nodes $w)|Where-Object {$_.Current.ControlType.ProgrammaticName -eq 'ControlType.Button' -and $_.Current.IsKeyboardFocusable})
$run=@($btns|Where-Object {$_.Current.Name -in @('Chạy hàm đã chọn','Run selected function')})
if($run.Count -ne 1 -or !$run[0].Current.IsEnabled){throw 'Run button unavailable'}
$f=@(exact $w 'runWorkerNow' 'Button')
if('MODE' -eq 'status'){
 @{status='EDITOR_READY';selected=($f.Count -eq 1);invoked=$false}|ConvertTo-Json -Compress
 exit
}
if($f.Count -ne 1){
 $selectors=@()
 foreach($b in $btns){$pat=$null;if($b.TryGetCurrentPattern([System.Windows.Automation.ExpandCollapsePattern]::Pattern,[ref]$pat)){$selectors+=,$b}}
 # The function dropdown is the expand/collapse button between Debug and Execution Log.
 $debug=@($btns|Where-Object {$_.Current.Name -in @('Gỡ lỗi hàm đã chọn','Debug selected function')})
 $log=@($btns|Where-Object {$_.Current.Name -in @('Mở bảng điều khiển nhật ký thực thi','Open execution log')})
 if($debug.Count -ne 1 -or $log.Count -ne 1){throw 'Function selector context missing'}
 $left=$debug[0].Current.BoundingRectangle.Right;$right=$log[0].Current.BoundingRectangle.Left
 $selectors=@($selectors|Where-Object {$_.Current.BoundingRectangle.Left -ge ($left-2) -and $_.Current.BoundingRectangle.Right -le ($right+2)})
 if($selectors.Count -ne 1){throw 'Function selector not unique'}
 $selectors[0].SetFocus()
 $selectorPattern=$selectors[0].GetCurrentPattern([System.Windows.Automation.ExpandCollapsePattern]::Pattern)
 if($selectorPattern.Current.ExpandCollapseState -eq [System.Windows.Automation.ExpandCollapseState]::Collapsed){$selectorPattern.Expand()}
 $opt=@()
 for($i=0;$i -lt 50 -and $opt.Count -eq 0;$i++){$opt=@(exact $w 'runWorkerNow' 'RadioButton');if($opt.Count -eq 0){Start-Sleep -Milliseconds 100}}
 if($opt.Count -ne 1){throw 'Function option missing'}
 $opt[0].GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
}
$f=@()
for($i=0;$i -lt 10 -and $f.Count -eq 0;$i++){$f=@(exact $w 'runWorkerNow' 'Button');if($f.Count -eq 0){Start-Sleep -Milliseconds 100}}
$run=@((nodes $w)|Where-Object {$_.Current.ControlType.ProgrammaticName -eq 'ControlType.Button' -and $_.Current.Name -in @('Chạy hàm đã chọn','Run selected function')})
if($f.Count -ne 1 -or $run.Count -ne 1 -or !$run[0].Current.IsEnabled){throw 'Function or Run not verified'}
$at=[DateTime]::UtcNow.ToString('o')
$run[0].GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
@{status='RUN_INVOKED';invoked=$true;invokedUtc=$at;function='runWorkerNow'}|ConvertTo-Json -Compress
'''
def main():
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['status','wake']);args=p.parse_args()
 ps=PS.replace('TARGET_URL_SHORT',URL.removeprefix('https://')).replace('TARGET_URL',URL).replace('MODE',args.mode)
 # Direct shell command, no policy or execution-policy modification.
 result=subprocess.run(['powershell.exe','-NoProfile','-Command',ps],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=60)
 if result.returncode:
  print(json.dumps({'status':'NOT_INVOKED_OR_UNCONFIRMED','reason':result.stderr.strip()[:500]}));return 1
 print(result.stdout.strip())
 return 0
if __name__=='__main__':raise SystemExit(main())
