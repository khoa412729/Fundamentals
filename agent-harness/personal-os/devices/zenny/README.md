# Zenny Harness 0.2.0

## Local realtime observation

Launch ZennyHarness.exe watch HWND PID INTERVAL_MS [png] with redirected stdin and stdout. Use decimal handles for a chosen window and its owning process. Interval is the desired minimum time between sample starts in milliseconds. The initial frame and changed frames are emitted as JSON lines. Metadata only by default. The optional png argument includes base64 client-area pixels, potentially sensitive. Keep pipes local and do not log images. No listener, microphone, desktop fallback, input injection or model calls.

Keep stdin open. Send stop followed by a newline or close stdin and drain stdout until the end record. Sequence numbers refer to changed samples within this process. captureMs and emitMs use its monotonic clock, before encoding for transmission. A writer can block on a full pipe. One pending sample is replaceable, bytes already in flight cannot be recalled. Drain continuously. A wedged target may block PrintWindow in the background capture thread. The client can terminate its own watch process. Exit 1 reports binding or capture failure.

The caller verifies window identity. PID and thread checks reduce accidental retargeting but cannot exclude handle reuse within a thread. No silent fallback to a wider region. Hidden or minimized targets are unavailable. Unsupported GPU surfaces can return blank or stale pixels. An unchanged stream is not proof of application success. Every sample still incurs PNG encoding. No desktop-scale FPS guarantee.

The Windows regression builds a separate offscreen nonactivating form and checks decoded pixels. A Zenny run at 640 by 360 and a 16 ms requested interval observed ten commanded changes with 19.18 ms median and 46.92 ms maximum command-to-PNG time via local pipes, excluding decode. Over 1513 ms including deliberate backpressure, 68 samples produced 29 changed images, 14 sent and 15 replaced. EOF, stop, target closure and incorrect PID tested. This is not model latency. See [source review](RESEARCH.md).

A repeat caught a real intermediate gray background erase in the test form. The fixture now paints in one pass. Four independent repeats on Zenny verified 40/40 requested pixel values. Pooled median 25.105 ms, nearest-rank p95 38.35 ms, max 44.94 ms. Each run replaced 15 queued changes under deliberate backpressure. Intermediate frames remain possible in real apps. Always verify the intended effect, not just any change.

## Build and basic use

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
