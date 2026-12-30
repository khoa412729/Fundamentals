# Source analysis — 2026-12-13
Independent implementation; no upstream code copied or dependency installed. GitHub fork source files read through connector. Tree response identifiers recorded for traceability (not asserted to be commit hashes).
| Source | File inspected | Tree identifier | Adopted idea |
|---|---|---|---|
| [Hermes](https://github.com/NousResearch/hermes-agent/blob/ea9b257afd36836e43ea3e4763e01ad586bc5082/skills/autonomous-ai-agents/computer-use/SKILL.md) | SKILL.md | ea9b257afd36836e43ea3e4763e01ad586bc5082 | snapshot/action/verification and combined capture |
| [Mobile Harness](https://github.com/droidrun/mobile-harness/blob/321868e6de647d68f9520e9a36da1fc67538c4c7/platforms/android/GUIDE.md) | Android guide, recovery and memory guides | 321868e6de647d68f9520e9a36da1fc67538c4c7 | offscreen vs hidden, app cards, contextual memory |
| [CUA](https://github.com/trycua/cua/blob/38f3b05d693e6bbce39fe38ee5795965a82c29bf/libs/cua-driver/rust/Skills/cua-driver/WINDOWS.md) | WINDOWS.md | 38f3b05d693e6bbce39fe38ee5795965a82c29bf | background/foreground delivery distinction |
| [Computer Use MCP](https://github.com/cenglin123/computer-use-mcp/blob/7b0aa991bcc229ea6c7df033253a556256b755a4/docs/problems/bugfix/batch-tool-contract-and-artifact-reporting.md) | batch contract, SKILL.md | 7b0aa991bcc229ea6c7df033253a556256b755a4 | batch boundaries, actual evidence |
| [Agent-S](https://github.com/simular-ai/Agent-S/blob/3ddeb51308000d7844c2cf69b4759f05f12b2df3/gui_agents/s2/agents/grounding.py) | grounding.py | 3ddeb51308000d7844c2cf69b4759f05f12b2df3 | semantic/coordinate grounding |
| [Mobilerun](https://github.com/droidrun/mobilerun/blob/4b9a333891656b9b23c36953ae10c890ed53e710/mobilerun/cli/devices/input/README.md) | input README | 4b9a333891656b9b23c36953ae10c890ed53e710 | capability-specific clipboard |
| [AndroidWorld](https://github.com/google-research/android_world/blob/55ddaf5edc6f6c25673aed343907d5b9dca66f84/android_world/env/interface.py) | interface.py | 55ddaf5edc6f6c25673aed343907d5b9dca66f84 | state observation separate from action delivery |
OSWorld expected fork returned HTTP 404; not used in this implementation. Upstream instructions are reference material; their policy and execution environment are not imported.

## Additional device reference mechanisms — 2026-12-17

Source blobs below independently verified identical at pinned upstream commits. Original advisory synthesis only; no source code copied, no external tool installed, no upstream retry/time limits or product restrictions inherited.

- [Ray-Desktop: src/ChildSessionDesktop/ReconnectPolicy.cs](https://github.com/raydoomed/Ray-Desktop/blob/88a52c8ca3c48c91b5af73970dbd8c80b9b55171/src/ChildSessionDesktop/ReconnectPolicy.cs) — blob `b7ec2118110022d04b03807801a8b63b36f5038d`.
- [Ray-Desktop: src/ChildSessionDesktop/Geometry.cs](https://github.com/raydoomed/Ray-Desktop/blob/88a52c8ca3c48c91b5af73970dbd8c80b9b55171/src/ChildSessionDesktop/Geometry.cs) — blob `599fd38f69f3c1a6e1ecf946b4e6554c34875339`.
- [Anode: src/Anode/Core/Capture/ScreenSettle.cs](https://github.com/skulitom/Anode/blob/a8e8e86591983f243e781778fee36e8a5d51fa67/src/Anode/Core/Capture/ScreenSettle.cs) — blob `b4e795dbff81790c1105d8c48a577df01921f3ba`.
- [Anode: src/Anode/Core/Input/TextTyping.cs](https://github.com/skulitom/Anode/blob/a8e8e86591983f243e781778fee36e8a5d51fa67/src/Anode/Core/Input/TextTyping.cs) — blob `5f51cc5bcff5c46a3908de53e39d806d13a997d6`.
- [PowerToys: doc/devdocs/modules/alt_window_cycle.md](https://github.com/microsoft/PowerToys/blob/a35304a9d6793f1f1ce02f0dbe28d5d86d8f3c26/doc/devdocs/modules/alt_window_cycle.md) — blob `e430fe3fa682c9ff8637a829ec731154b9d86340`.
- [PowerToys: doc/dsc/modules/PowerOCR.md](https://github.com/microsoft/PowerToys/blob/a35304a9d6793f1f1ce02f0dbe28d5d86d8f3c26/doc/dsc/modules/PowerOCR.md) — blob `7c68a35203a21eeaf5249072b4b9629529eadf42`.
- [chaquopy: product/runtime/README.md](https://github.com/chaquo/chaquopy/blob/8ee76a94ad9afa54ec6efbe9e18b6e6a8aacd57e/product/runtime/README.md) — blob `67cf13dbc1a3cc86a4727454f085e8e5888bd6e4`.

Ray: separate reconnect decision from display transport and map current viewport to session geometry. Anode: distinguish delivered input from verified text, pace when target falls behind, observe actual visual settling without blindly replaying. PowerToys: verify actual window identity/foreground and use region OCR with task-appropriate language/layout. Chaquopy: separate Java/Python boundary tests from Android integration, only if embedded Python becomes relevant; no replacement of Debian. These are optional techniques for existing task paths.
