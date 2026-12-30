"""Exercise native readback and isolated browser rendering on synthetic data."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

OBSERVE = r"""
$ErrorActionPreference='Stop'
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
Add-Type -TypeDefinition @"
using System.Runtime.InteropServices;
public static class Observation {
 [DllImport("user32.dll")] public static extern System.IntPtr GetForegroundWindow();
 [DllImport("user32.dll")] public static extern uint GetClipboardSequenceNumber();
}
"@
$d=New-Object -ComObject Scripting.Dictionary
$d.Add('fixture',42)
@{
 uia=$null -ne [Windows.Automation.AutomationElement]::RootElement.Current.ControlType
 com=$d.Item('fixture') -eq 42
 ocrEngine=$null -ne [Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]::TryCreateFromUserProfileLanguages()
 foreground=[Observation]::GetForegroundWindow().ToInt64()
 clipboard=[Observation]::GetClipboardSequenceNumber()
} | ConvertTo-Json -Compress
"""


def observe():
    return json.loads(subprocess.check_output(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", OBSERVE]))


OCR = r"""
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null=[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
$null=[Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
$null=[Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
$method=[System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
 $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and
 $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation' + [char]96 + '1'
} | Select-Object -First 1
function Resolve-Operation($operation, [Type]$type) {
 $method.MakeGenericMethod($type).Invoke($null,@($operation)).GetAwaiter().GetResult()
}
$file=Resolve-Operation ([Windows.Storage.StorageFile]::GetFileFromPathAsync($env:ZH_IMAGE)) ([Windows.Storage.StorageFile])
$stream=Resolve-Operation ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
try {
 $decoder=Resolve-Operation ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
 $bitmap=Resolve-Operation ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
 $engine=[Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
 $result=Resolve-Operation ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
 [int]($result.Text -match 'WINDOWS')
} finally { $stream.Dispose() }
"""


def browser():
    edge = Path(os.environ["ProgramFiles(x86)"]) / "Microsoft/Edge/Application/msedge.exe"
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "fixture.html"
        value = "Ti\u1ebfng Vi\u1ec7t"
        page.write_text("<meta charset=utf-8><p style='font:56px Arial'>WINDOWS</p><input id=q><script>"
                        f"q.value='{value}';document.title=q.value</script>", encoding="utf8")
        p = subprocess.run([str(edge), "--headless", "--disable-background-networking",
                            "--no-first-run", "--no-default-browser-check",
                            "--user-data-dir=" + str(page.parent / "profile"),
                            "--dump-dom", page.as_uri()], capture_output=True)
        dom = p.returncode == 0 and f"<title>{value}</title>".encode() in p.stdout
        image = page.with_suffix(".png")
        subprocess.run([*p.args[:-2], "--screenshot=" + str(image), page.as_uri()],
                       capture_output=True, check=True)
        ocr = subprocess.check_output(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", OCR],
            env=dict(os.environ, ZH_IMAGE=str(image)))
        return dom, ocr.strip() == b"1"


if __name__ == "__main__":
    start = time.monotonic()
    before = observe()
    edge_ok, ocr_ok = browser()
    after = observe()
    checks = {k: before[k] and after[k] for k in ("uia", "com", "ocrEngine")}
    checks["ocrReadback"] = ocr_ok
    checks["edgeUnicode"] = edge_ok
    print(json.dumps(dict(checks=checks,
                          foregroundEndpointsEqual=before["foreground"] == after["foreground"],
                          clipboardSequenceEqual=before["clipboard"] == after["clipboard"],
                          elapsed_ms=round(1000 * (time.monotonic() - start)))))
    raise SystemExit(0 if all(checks.values()) else 1)
