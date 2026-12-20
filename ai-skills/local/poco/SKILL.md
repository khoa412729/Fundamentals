---
name: poco
description: Use for any work on the owner's POCO Android phone (device "POCO" in Remote Desktop Commander) or its Debian guest - opening or controlling apps, reading the screen, running the POCO runtime, building or releasing the POCO app. Gives the entry route and points to the existing docs; it grants no permissions.
---

# POCO

Entry route and pointers only. The source of truth is the POCO repo (khoa412729/POCO: AGENTS.md, README.md, embedded/README.md, runtime/RUNTIME-LEARNED.md, docs/poco-continuous-release.md) and Universal HCI (khoa412729/Fundamentals: ai-skills/local/universal-hci). Where they disagree with this page, they win.

## Where am I?
- Remote Desktop Commander, device "POCO": you are in the POCO app's own Android shell (app uid). It cannot start other apps or inject input. Use the route below.
- Claude Code in the POCO Debian guest (user droid): the runtime is local at ~/AI-Workspace/Runtime/POCO-Agent. Skip to step 3.
- A checkout of the POCO repo elsewhere (Zenny, cloud): read AGENTS.md first. Only `--capabilities` works offline.

## Entry route from Remote Desktop Commander
1. Android shell uid (2000): `node "$POCO_TERMINAL" -c '<cmd>' </dev/null`. Check with `id -u`. Open an app: `monkey -p <package> -c android.intent.category.LAUNCHER 1`.
2. Debian guest: `node "$POCO" probe` (read-only, never starts the VM), then `node "$POCO" exec '<cmd>'`. The answer is JSON with exit_code, stdout and stderr. File transfer: see embedded/README.md.
3. Runtime, inside the guest: `cd ~/AI-Workspace/Runtime/POCO-Agent && python3 unified_runtime.py --discover`. It lists the typed operations, virtual-display and native-job entry points and current readiness. If `native.connected` is false, run it again before dispatching anything. `--skill-context` returns Universal HCI: read it before any GUI task. Check a typed plan with `--validate PLAN` before `--execute PLAN`.

## Working rules
- Prefer runtime operations, which observe and verify, over raw `input` or `screencap` through $POCO_TERMINAL. Use the raw route only for a step the runtime cannot do.
- Observe, act, verify, as Universal HCI says. An accepted command does not prove the app changed. Never repeat an uncertain send, upload or delete before checking its result.
- Keep the owner's foreground and input. Work in the background or on POCO's virtual display. Don't launch POCO's MainActivity to test it, and don't take focus back if the owner switches apps.
- Reuse the shared primitives in RUNTIME-LEARNED.md before writing an app-specific workflow.

## Hazards
- A push to the `rebirth` branch can install a new APK on the phone. Keep docs on `main`, and read docs/poco-continuous-release.md before any release.
- Don't open Android's Terminal from its system icon, and never move a live Terminal window between displays: Android 16 recreates the window and can stop the Debian VM. Use POCO's own control (`vm_open`).
- Codex and Claude Code may share the Debian `POCO-main` checkout. Check `git status` and open PRs before editing, and keep a peer's uncommitted work.
- Never print or copy keys, tokens or enrollment files (~/.nova-debian, droidpilot.token, .nova-rdc-*).
