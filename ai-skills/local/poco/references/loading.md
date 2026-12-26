# How each client gets the POCO skill

One source: `ai-skills/local/poco` on Fundamentals `main`. Everything else points to it or is a dated copy of `SKILL.md`. Change the source, raise `version` in its header, then do the steps below that apply.

| Client | How it loads | After a change |
| --- | --- | --- |
| Claude Chat, Cowork, cloud Claude Code | Plugin `poco` on the owner's claude.ai account. Claude picks it from the description | Upload a new version (below) |
| Claude Code in Debian (Claude Remote Control) | `~/.claude/skills/poco`, a link into Debian's Fundamentals checkout. The account copy is there too | `git pull` in that checkout |
| Codex in Debian | `~/.codex/skills/poco`, the same link | `git pull` in that checkout |
| ChatGPT and any client with only Desktop Commander | `python3 unified_runtime.py --skill-context` returns this skill and Universal HCI. The owner pastes the text in [chatgpt-instructions.md](https://github.com/khoa412729/Fundamentals/blob/main/ai-skills/local/universal-hci/references/chatgpt-instructions.md) into the project once | `git pull` in that checkout |
| Claude Code or Codex in a repository checkout | `AGENTS.md` of POCO and Fundamentals name the skill | Nothing |

In Debian `~/AI-Workspace/Knowledge/Skills/poco` and `…/universal-hci` are links into `~/AI-Workspace/Repositories/Fundamentals/ai-skills/local/`, so one `git pull --ff-only` updates every client there. The checkout is sparse and must include both folders (`git sparse-checkout list`). To set the links up again:

```sh
cd ~/AI-Workspace/Repositories/Fundamentals && git sparse-checkout add ai-skills/local/poco && git pull --ff-only
for d in ~/AI-Workspace/Knowledge/Skills ~/.claude/skills ~/.codex/skills; do ln -sfn "$PWD/ai-skills/local/poco" "$d/poco"; done
```

**The account copy.** It is the plugin `poco` under My Uploads on claude.ai. In a Claude Code session with the `SavePlugin` tool, save a folder that holds `.claude-plugin/plugin.json` (name `poco`) and `skills/poco/` with this folder's files; the owner confirms once. Where that is refused, as in a cloud session, use the page `claude.ai/plugins/yours`: open Poco, its menu button, **Upload new version**, and give it a zip of the skill itself (`poco/SKILL.md`, `poco/references/…`), not of the plugin. It replaces all files and keeps earlier versions. With the owner's yes an agent can do this in Chrome on a hidden display of the phone (done on 26 December; the file picker is described in RUNTIME-LEARNED). A copy that has fallen behind still works, because its first call compares `version` with Debian's.

**Codex and ChatGPT plugins.** The plugins `universal-hci` 1.0.3 and `personal-ai-os` 1.0.0 in the owner's ChatGPT account date from 13 December and describe retired routes (DroidPilot, Termux, ACC). Codex in Debian can load them too. This skill wins over them. Only the owner can update or remove them, in ChatGPT.

**Claude Chat** has no shell of its own on the phone. It needs the Desktop Commander connector switched on in the conversation; the skill then tells it which calls to make. Claude in the phone's own app and at claude.ai/code can also open a Claude Remote Control session named POCO, which runs in Debian.
