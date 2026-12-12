# ACC Android node v0.1 — isolated pilot candidate

Status: STAGED / NOT_DEPLOYED. Android/Termux device acceptance pending. This is an alternative lightweight execution target within the existing infrastructure project, not a replacement scheduler or a claim of always-on operation.

- No root, incoming ports, arbitrary shell API, credential, personal storage permission, network request, or paid AI API.
- The existing Termux-MCP fork offers general shell and device capabilities; it is NOT required or exposed by this pilot. Its default loopback configuration is not an authenticated remote transport. Do not expose it to the Internet.
- Run only the fixed local checks. The node accepts an exact completed ACC daily rev16 receipt through an explicitly supplied private local inbox from a trusted host. This is host-mediated, not authentication; the digest checks integrity, not identity. Do not put real receipts in GitHub or public chat. No automatic transport or remote admission yet. Local state is separate from Zenny, not a shared deduplication ledger: do not route the same production receipt to both.
- Android workspace_verify and knowledge_stats are intentionally limited to the node's private SQLite state and receipt ledger, not Windows workspace or personal knowledge coverage.
- Existing ACC release, schedule, registry, Zenny and OCI remain unchanged. The candidate must reject later releases until explicitly reviewed. No production routing or always-on acceptance from fixtures.

## On the Android device

Install official Termux from https://f-droid.org/packages/com.termux/ or https://github.com/termux/termux-app/releases (do not mix sources with existing plugins or uninstall existing data). If already installed, retain it. Use the exact reviewed commit, not an unpinned download or pip install of a shell-control server.

```sh
pkg install -y python git
git clone --depth 1 https://github.com/khoa412729/Fundamentals.git ~/acc-android
cd ~/acc-android
# Verify HEAD against the supplied reviewed commit before running.
python automation/android-node/node.py self-test
python automation/android-node/node.py probe
```

The first command is a fixture self-test, the second is a live local Python/SQLite check. Probe creates only private node state under the Termux home directory. For a short owner-supervised screen-off check, run `python automation/android-node/node.py trial --minutes 5`. It ends automatically, emits heartbeats and never claims continuous availability. No boot persistence, wake lock or permanent background process is installed at this stage. Disable battery restrictions for Termux only if owner chooses to proceed, then verify actual background behavior and heat/battery. A later dedicated transport and boot/recovery test require a supported connection and authorization; do not expose a public command endpoint. Stop with Ctrl+C. No production receipt may be delivered until live phone acceptance, current release and exclusive routing are established.
