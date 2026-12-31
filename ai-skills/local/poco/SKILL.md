---
name: poco
description: Use whenever the owner asks for anything on their POCO Android phone or its Debian guest, in any wording and without naming tools - "mở app", "xem trên điện thoại", "tìm trên YouTube", "chụp màn hình", "chép tệp", "kiểm tra máy", Messenger, Wild Rift, Settings, long jobs, building or releasing POCO Harness (formerly AI Connector). Reached through Remote Desktop Commander (device "POCO"), Claude Remote Control, or Codex in Debian. Teaches how to choose a route, drive apps on a hidden display, verify and recover; it grants no permissions.
metadata:
  version: "2026-12-31.1"
---

# POCO

Use the phone as your own working environment. Take the owner's request in plain words, choose the route yourself, do the work, check the real result, and report it. Do not ask the owner for steps, tool names or this page.

This page chooses the route. Details stay with their source, and the source wins: [runtime knowledge](https://github.com/khoa412729/POCO/blob/main/runtime/RUNTIME-LEARNED.md), [Debian and transport](https://github.com/khoa412729/POCO/blob/main/embedded/README.md), [runtime interface](https://github.com/khoa412729/POCO/blob/main/README.md), [releases](https://github.com/khoa412729/POCO/blob/main/docs/poco-continuous-release.md), and [app cards](https://github.com/khoa412729/Fundamentals/blob/main/agent-harness/personal-os/devices/references/app-cards.md).

For GUI tasks, use the current Android adapter. Observe the focused surface, perform the requested action, then verify the actual change. Consult ~/AI-Workspace/Repositories/Fundamentals/agent-harness/personal-os/devices/ for interaction-guide.md, references/interaction.md, references/app-cards.md and the optional strategy.mjs helper as needed.

## 1. Enter

| You have | Android app and shell | Debian | Debian with Android |
| --- | --- | --- | --- |
| Desktop Commander tools (Claude Chat, cloud sessions, ChatGPT) | `node "$POCO" android …`, `node "$POCO_TERMINAL" -c '…' </dev/null` | `node "$POCO" exec '…'` | `node "$POCO" exec-android '…'` |
| A shell in Debian (Claude Remote Control, Codex) | through the last column: `$RUN node $R/poco-android.cjs …`, `$RUN node $R/poco-terminal.cjs -c '…' </dev/null` | directly | `$RUN …` |

Below, `$R` stands for the runtime folder in Debian, `~/AI-Workspace/Runtime/POCO-Agent`, and `$RUN` for `python3 ~/AI-Workspace/Runtime/POCO-Agent/poco_connect.py --run`. Write both out in full. The scripts work from any folder.

No tool for either way: load the Desktop Commander connector (its tools may be deferred; search for them), then `list_devices` and pick POCO.

First call. Check screen, ADB, Debian and jobs. Fetch the candidate separately from the linked guides.

```sh
node "$POCO" android core; node "$POCO" exec 'git -C ~/AI-Workspace/Repositories/Fundamentals fetch -q --no-recurse-submodules origin main && git -C ~/AI-Workspace/Repositories/Fundamentals rev-parse HEAD FETCH_HEAD; grep -m1 version: ~/AI-Workspace/Knowledge/Skills/poco/SKILL.md; python3 ~/AI-Workspace/Runtime/POCO-Agent/app_session.py list'
```

In Debian: `$RUN python3 $R/ui_agent.py core`, and the same `git` line. For a changed revision follow [loading](references/loading.md) before activating changed instructions. Keep using verified guides for independent work. `DEVICE_LOCKED` is normal: hidden displays work while the phone is locked and dark.

## 2. Choose the route

Use local-first on the intended device: native Android/Debian shell, the existing POCO runtime, or Desktop Commander Local MCP, whichever can do the job simply and reliably. Use Desktop Commander Remote only when no existing local route can reach, execute or verify the request; a cloud client without a local connection uses Remote as its bridge and batches local device work. Preserve authorization and reconcile uncertain effects before fallback.

Take the first that can do the job.

1. **Ask Android directly**: `node "$POCO" android capability '{"op":"device"}'`, also `network`, `notifications`, `media_list`, `file_list` and `{"op":"audio_get","stream":"music"}`; or a shell command (`settings get`, `dumpsys`, `pm list packages`). Facts seldom need a screen.
2. **Files**: `/mnt/shared` in Debian is Android's Download folder. `node "$POCO" put|get LOCAL REMOTE`; the local path comes first both ways.
3. **A typed plan** when one of its operations fits: `unified_runtime.py --execute`, for example `open_text_file`, `read_image_file`.
4. **The app on a hidden display**: `app_session.py`, below.
5. **The owner's own screen** (`--physical-session`) only when the task means that screen.

Looking for a command: `python3 $R/unified_runtime.py --discover` (Debian with Android) is 37 KB, so filter it:

```sh
python3 ~/AI-Workspace/Runtime/POCO-Agent/unified_runtime.py --discover | python3 -c 'import json,sys; [print(c["via"], c["op"], c.get("args")) for c in json.load(sys.stdin)["native"]["catalog"]["commands"]]' | grep -i WORD
```

## 3. Drive an app

For app_session.py on POCO Debian, Codex workspace-write denied Unix socket access in the tested 0.179/0.180 setups. When that restriction applies, use the existing Desktop Commander Debian route directly if available. Check `app_session.py list` there and reuse the open session. EPERM does not mean the app is closed. Verify the screen after acting. Other device operations still use the normal route selection.

`open` holds the hidden display, `do` sends steps from any later call. From Desktop Commander, both in one call:

```sh
A='python3 ~/AI-Workspace/Runtime/POCO-Agent/app_session.py'; P=com.google.android.youtube
(node "$POCO" exec-android "$A open $P" >/dev/null 2>&1 &)
node "$POCO" exec "$A do $P look"
node "$POCO" exec "$A do $P 'tap \"Tìm kiếm\"' 'type - \"cách pha cà phê phin\"' 'key enter' 'wait \"lượt xem\"' look"
```

In Debian run `$RUN python3 $R/app_session.py open PACKAGE` as a background command and call `python3 $R/app_session.py do PACKAGE …` directly. `do` waits up to 30 s for a session that is still opening. For one short errand `run PACKAGE STEP …` opens, works and closes.

- For a known label, `look WORD` filters visible items on the device. Expand to `look` or the current tree if ambiguous or missing. For known navigation sequences, use [verified page-specific postconditions](https://github.com/khoa412729/Fundamentals/blob/main/agent-harness/resource/README.md#focused-gui-observation-and-verified-batching-on-poco) when a persistent tab label alone would also match before a tap.
- `look` lists the page in a few short lines: id, position, text, `press`, `field`, `on`. Then `tap`, `type`, `chain`, `scroll`, `go URL`, `text all`, `ocr`, `shot`, `key`, `wait`, `close`. `python3 $R/app_session.py` alone explains each.
- Send every step you already know in one `do`. It stops at the first failure and says why. Look again there; do not repeat blindly.
- A link is the shortest way in: `go https://…`, `go "market://details?id=…"`. Known presses: `chain "Hẹn giờ => Bắt đầu"`.
- No items on the page (games, canvas): `ocr`, or `shot` a JPEG, `get` it and look at it with your own image reading; then `tap X,Y`.
- Lists: `text all`. Long or repeated work: write a small Python script in Debian around `app_session.py` or the primitives in RUNTIME-LEARNED, and run it as a job.
- Read the app's card first if there is one. After the work, `close`.

## 4. Long work, drops and recovery

- A Desktop Commander call returns after 3 s with a PID; read the rest with `read_process_output`. An answer with `"status":"running"` and a `call_id` has been sent: read it with `get_tool_result`, do not send it again. The free plan has about 10,000 calls a month, so put work together.
- For minutes or hours: `poco-job run --title 'what it is' '…'` in Debian, then `poco-job follow ID` from any later call or session. It survives a lost connection. Asked about work that another session started: `poco-job list` has it, with its title; `poco-job output ID` reads it. `COMMAND_OUTCOME_UNKNOWN` carries the id to follow.
- When reconciling several already-listed jobs, use one `poco-job list` and the [optional batched status receipt](https://github.com/khoa412729/Fundamentals/blob/main/agent-harness/resource/README.md#on-demand-poco-batched-job-status-receipt) on Debian. It preserves selected status fields and missing IDs; inspect current status/output and actual effects where necessary. Do not reread each unchanged terminal status or return private command/cwd metadata only to learn its state.
- `REOBSERVE_REQUIRED`, "display was opened again": look, then go on. "May have reached the app": check the result in the app before sending anything again.
- `Target active on physical display`: the owner has this app open. Use route 1 or wait.
- No ADB: `python3 $R/poco_connect.py --request-restore` in Debian; it needs Wi-Fi. Debian or a way in is down: the [POCO rescue](https://github.com/khoa412729/POCO/actions/workflows/poco-rescue.yml) workflow restarts Claude Remote Control or Desktop Commander.
- `workflow.lock` is held: another agent runs a plan. Wait for it.

## 5. Rules that hold everywhere

- An accepted command is not a result. Check what the task was for: the text on the page, the file and its checksum, the message in the conversation. Say what was checked and what was not.
- Never repeat a send, upload, purchase or delete whose outcome is unknown.
- Leave the owner's foreground, input and sound alone. Do not launch POCO Harness's own screen to test it.
- Never open Android's Terminal from its icon or move its window to another display: that stops Debian.
- A push to POCO's `rebirth` branch can install an app on the phone. Once the tests pass, do it yourself without asking and report it afterwards. Keep documents on `main`.
- Codex and Claude may share a checkout. Look at `git status` and open pull requests before editing, and keep a peer's uncommitted work.
- Never print or copy keys, tokens or enrollment files (`~/.nova-debian`, `droidpilot.token`, `.nova-rdc-*`), and keep what you read on the owner's screens out of public records.

Something new that worked or failed belongs in the app card or in RUNTIME-LEARNED, with date, app version and result. How each client gets this page, and how to update it: [references/loading.md](references/loading.md).
