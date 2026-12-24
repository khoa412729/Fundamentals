---
name: poco
description: Use for any work on the owner's POCO Android phone (device "POCO" in Remote Desktop Commander) or its Debian guest - opening or controlling apps, reading the screen, running the POCO runtime, building or releasing the POCO app. Gives the entry route and points to the existing docs; it grants no permissions.
---

# POCO

Entry route and pointers only. The source of truth is the POCO repo (khoa412729/POCO: AGENTS.md, README.md, embedded/README.md, runtime/RUNTIME-LEARNED.md, docs/poco-continuous-release.md) and Universal HCI (khoa412729/Fundamentals: ai-skills/local/universal-hci). Where they disagree with this page, they win.

## Choose your entry point
- **Remote Desktop Commander (POCO).** You start in the Android app shell. For Android shell commands, check that `node "$POCO_TERMINAL" -c 'id -u' </dev/null` returns UID 2000. For Debian, run `node "$POCO" probe` (read-only, never starts the VM). Use `node "$POCO" exec '<cmd>'` for guest-only work. See embedded/README.md for file transfer.
- **Claude Code inside Debian.** Run the runtime from `~/AI-Workspace/Runtime/POCO-Agent`. Claude Remote Control starts here. Local commands work directly. Put `python3 poco_connect.py --run` in front of a command that needs Android: `python3 poco_connect.py --run python3 unified_runtime.py --discover`, or `python3 poco_connect.py --run node poco-terminal.cjs -c '<shell>' </dev/null` for an Android shell. If the phone's ADB is off, `python3 poco_connect.py --request-restore` asks POCO to bring it back; it needs Wi-Fi.
- **Neither answers.** The [POCO rescue](https://github.com/khoa412729/POCO/actions/workflows/poco-rescue.yml) workflow on GitHub shows the state of Claude Remote Control and Desktop Commander and restarts one. It runs in Debian, so Debian must be up.
- **Offline checkout.** Read AGENTS.md and follow the POCO README for setup. In `runtime/`, use `python3 unified_runtime.py --capabilities` to list operations and `python3 unified_runtime.py --validate PLAN` to check a quoted JSON plan. Neither checks live device readiness.

## Connect the runtime to Android
From the Android app shell, use `exec-android` for each command that needs the native service. It forwards a private socket for that invocation. Plain `exec` leaves guest loopback separate from Android.

```sh
node "$POCO" exec-android 'cd "$HOME/AI-Workspace/Runtime/POCO-Agent" && python3 unified_runtime.py --discover'
```

The operation list can appear even when disconnected. Check `native.connected`, any `native.error` and the relevant `native.readiness` fields before native work. If disconnected, check the [forwarded session](https://github.com/khoa412729/POCO/blob/main/embedded/README.md#guest-to-android-transport) and service status, then rediscover. Check a typed plan with `--validate PLAN` before `--execute PLAN`.

Before GUI work, run `python3 unified_runtime.py --skill-context` in the guest runtime directory. If the command fails, `available` is false or the content is incomplete, read [Universal HCI](https://github.com/khoa412729/Fundamentals/tree/main/ai-skills/local/universal-hci) including `SKILL.md`, `references/interaction.md` and the relevant entries in `references/app-cards.md`.

## Working rules
- Prefer runtime operations, which observe and verify, over raw `input` or `screencap` through $POCO_TERMINAL. Use the raw route only for a step the runtime cannot do.
- Observe, act, verify, as Universal HCI says. An accepted command does not prove the app changed. Never repeat an uncertain send, upload or delete before checking its result.
- Keep the owner's foreground and input. Work in the background or open apps on an isolated display with `--auto-session paired PACKAGE`. Use `--physical-session` only for intentional physical-screen work. Don't launch POCO's MainActivity to test it, and don't take focus back if the owner switches apps.
- Reuse the shared primitives in RUNTIME-LEARNED.md before writing an app-specific workflow.

## Hazards
- A push to the `rebirth` branch can install a new APK on the phone. Keep docs on `main`, and read docs/poco-continuous-release.md before any release.
- Don't open Android's Terminal from its system icon, and never move a live Terminal window between displays: Android 16 recreates the window and can stop the Debian VM. Use POCO's own control (`vm_open`).
- Codex and Claude Code may share the Debian `POCO-main` checkout. Check `git status` and open PRs before editing, and keep a peer's uncommitted work.
- Never print or copy keys, tokens or enrollment files (~/.nova-debian, droidpilot.token, .nova-rdc-*).
