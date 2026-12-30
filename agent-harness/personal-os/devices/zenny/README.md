# Zenny Harness 0.1.0

Build from the repository root on Windows with the .NET Framework 4.x C# compiler. Use an output directory outside the checkout.

    $app = 'agent-harness/personal-os/devices/zenny'
    $out = Join-Path $env:TEMP 'ZennyBuild'
    & "$app/build.ps1" -OutputDirectory $out
    $exe = Join-Path $out 'ZennyHarness.exe'
    python -B "$app/test.py" $exe

Launch the EXE for the dashboard. The Move to tray button keeps the application open until Exit. Use the tray menu to reopen the window. For CLI use a pipeline in PowerShell so it waits for the Windows executable and reads JSON.

    & $exe status | ConvertFrom-Json
    & $exe receipts | ConvertFrom-Json
    & $exe copy $source $destination | ConvertFrom-Json
    & $exe tray

Copy takes a readable ordinary source file and an exact destination filename in an existing directory. Content only. A same-directory temporary file is flushed and hashed before a non-replacing move. The final destination is read back. Matching content returns ALREADY_MATCHES. Different content returns failure without overwriting. After interruption check the final file before retry. A hard stop can leave a .zh- temporary file. JSON success is on stdout, failures return nonzero. No file names or data are included in copy output.

For the existing device layout place the EXE under Runtime/ZennyHarness alongside the ZennyUniversalAgent directory under Runtime. For legacy diagnostics only, python.path beside the EXE contains the absolute path to the trusted Python interpreter, UTF-8. Keep both the install directory and interpreter under owner control. Never distribute this local file. The packaged readers use isolated Python and return compact results. Without integration, status returns agent null and receipts is unavailable. The receipts view counts existing agent jobs, not the new GUI copies.

To update, build and verify in staging, exit the previous app, preserve the prior binary and local binding and replace the executable. Restore the prior binary for rollback. For first-install removal exit the app and remove its shortcut and installation directory only. Keep the sibling runtime and jobs.
