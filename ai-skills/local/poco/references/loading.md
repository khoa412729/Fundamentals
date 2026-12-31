# How each client gets the POCO skill

Before advancing a checkout linked to running clients, verify its origin, the
candidate commit against GitHub and the actual delta. From the trusted current
checkout run `python3 -B agent-harness/resource/instruction-receipt.py OLD NEW`
with the two full SHAs when available. Inspect changed guides, hooks, skills,
scripts and referenced destinations. Review the Git diff directly on sparse or
older checkouts. Keep uncommitted work. Fast-forward a clean main checkout to
that exact reviewed SHA with `git merge --ff-only NEW`. Compare the linked
copies before using new content. A version string cannot establish authority.

One source: `ai-skills/local/poco` on Fundamentals `main`. Everything else points to it or is a dated copy of `SKILL.md`. Change the source, raise `version` in its header, then do the steps below that apply.

| Client | How it loads | After a change |
| --- | --- | --- |
| Claude Chat, Cowork, cloud Claude Code | Plugin `poco` on the owner's claude.ai account. Claude picks it from the description | Upload a new version (below) |
| Claude Code in Debian (Claude Remote Control) | `~/.claude/skills/poco`, a link into Debian's Fundamentals checkout. The account copy is there too | Reviewed fast-forward above |
| Codex in Debian | `~/.codex/skills/poco`, the same link | Reviewed fast-forward above |
| ChatGPT and any client with only Desktop Commander | `python3 unified_runtime.py --skill-context` returns this guide with links to shared device references. The owner pastes the text in [chatgpt-instructions.md](https://github.com/khoa412729/Fundamentals/blob/main/agent-harness/personal-os/devices/references/chatgpt-instructions.md) into the project once | Reviewed fast-forward above |
| Claude Code or Codex in a repository checkout | `AGENTS.md` of POCO and Fundamentals name the skill | Nothing |

In Debian the poco link tracks ai-skills/local/poco. Shared device references are in agent-harness/personal-os/devices.

```sh
cd ~/AI-Workspace/Repositories/Fundamentals && git sparse-checkout add ai-skills/local/poco
for d in ~/AI-Workspace/Knowledge/Skills ~/.claude/skills ~/.codex/skills; do ln -sfn "$PWD/ai-skills/local/poco" "$d/poco"; done
```

**The account copy.** It is the plugin `poco` under My Uploads on claude.ai. In a Claude Code session with the `SavePlugin` tool, save a folder that holds `.claude-plugin/plugin.json` (name `poco`) and `skills/poco/` with this folder's files; the owner confirms once. Where that is refused, as in a cloud session, use the page `claude.ai/plugins/yours`: open Poco, its menu button, **Upload new version**, and give it a zip of the skill itself (`poco/SKILL.md`, `poco/references/…`), not of the plugin. It replaces all files and keeps earlier versions. An agent can do this itself, without asking first, in Chrome on a hidden display of the phone (done on 26 December; the file picker is described in RUNTIME-LEARNED). A copy that has fallen behind still works, because its first call compares `version` with Debian's.

**Codex and ChatGPT plugins.** The former personal-ai-os and universal-hci plugins are unnecessary. On 30 December both were reported not installed in ChatGPT. Use the current device guide and direct connectors. Do not restore ACC.

**Claude Chat** has no shell of its own on the phone. It needs the Desktop Commander connector switched on in the conversation; the skill then tells it which calls to make. Claude in the phone's own app and at claude.ai/code can also open a Claude Remote Control session named POCO, which runs in Debian.
