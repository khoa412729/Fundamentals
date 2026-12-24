# AI Skills Library

Upstream source snapshots, pinned as Git submodules. This library preserves upstream authorship, file layout, licenses and history. It does not claim ownership of third-party work.

| Source | Purpose | Pinned commit |
|---|---|---|
| [anthropic](https://github.com/anthropics/skills) | 19 official Anthropic example skills | `c82f95bc9d46711013adb11f692bcd915f559ce0` |
| [openai-legacy](https://github.com/openai/skills) | Deprecated Codex skills catalog; reference only | `49f948faa9258a0c61caceaf225e179651397431` |
| [openai-plugins](https://github.com/openai/plugins) | Current OpenAI plugin and skill examples | `981b02c0c44058b595f3b4180002c3ae3c806d40` |

## Download

```bash
git clone --recurse-submodules https://github.com/khoa412729/Fundamentals.git
# Or, from an existing clone:
git pull
git submodule update --init --recursive
```

This obtains the upstream files; it does not install or execute them. GitHub source links remain available directly.

## Use and maintenance

- Anthropic skills are in `anthropic/skills/`. Review the individual LICENSE.txt and third-party notices.
- Legacy OpenAI skills are in `openai-legacy/skills/`. The upstream README marks this repository deprecated; prefer `openai-plugins/` for new integrations.
- Before installing any skill, inspect SKILL.md, scripts, dependencies, and permissions; do not run unknown scripts automatically. Installation paths and supported tools vary by agent.
- To update snapshots deliberately, run `git submodule update --remote`, inspect changes and licenses, then commit the new gitlinks. No automatic updates are enabled.
- Keep original licenses and notices intact. Store personal modifications separately; public access does not mean every file has identical reuse terms.

Upstream standard: https://agentskills.io/

## Local skill routing
For Windows or Android GUI control (keyboard, mouse, touchpad, touchscreen, scrolling, app navigation and batch interaction), load [Universal HCI](local/universal-hci/SKILL.md) before planning and use the current device adapter's actual capabilities. See [runtime binding](local/universal-hci/references/runtime-binding.md) and [live fixture results](local/universal-hci/evals/live-20261213.json). This is a context-discovery instruction, not a permission change or proof of automatic ChatGPT loading.

- [Autonomous Steering](local/autonomous-steering/SKILL.md): general outcome-driven decision guidance, proportional execution, proactive documentation/GitHub research and evidence-based adaptation. Reuse existing tools and learning mechanisms; no additional runtime or admission gate.
- [POCO](local/poco/SKILL.md): entry route for an agent that reaches the POCO phone through Remote Desktop Commander or works in its Debian guest, with pointers to the POCO repository docs and Universal HCI. Load it as a Claude account skill so Claude apps and Claude Code on the guest both receive it.
