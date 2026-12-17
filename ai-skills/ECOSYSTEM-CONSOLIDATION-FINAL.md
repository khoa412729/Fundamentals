# External fork consolidation — source preservation

Scope: repository maintenance only. Existing device runtime code, release, schedules and permissions unchanged.

Ten redundant owner forks were removed after audit and, where relevant, local clone origin migration. The remaining two external forks have no owner-only commits in the previously verified default branches. Their local customizations are not upstream releases.

| External upstream | Baseline HEAD | Local changed files | Recovery verification |
|---|---|---:|---|
| [LocalRDP](https://github.com/charles-cty/LocalRDP) | eb555fc9a8a2c2b0afe44f7380470d26c66443c0 | 4 | PASS |
| [DroidPilot](https://github.com/youichi-uda/droidpilot) | 73e5b3f69bd4ed2077b358c5121941430c199925 | 10 | PASS |

Both baseline commits were independently retrieved from the public upstream. Local source preservation includes a changed-file ZIP with SHA-256 manifest and a binary-capable tracked diff; the ZIP also covers untracked source. The repositories are shallow. Initial standalone bundle clone failed because parent history was missing, so the bundle alone is NOT an accepted restore artifact. Recovery clones were created from the local shallow repositories, checked out at the exact baseline, checked with git fsck, and all changed files overlaid from the ZIP. Each restored file matched the original byte-for-byte; git status and HEAD matched. Both live and recovery clone origin URLs were then changed to their upstreams; original HEAD and dirty status retained.

Private checkpoint contents remain on the owning devices. No local source, host paths, authentication material, configuration, or receipts are published. This is a source preservation receipt, not a functional test, build, release, or off-device disaster-recovery claim. Do not pull/reset/clean dirty source trees as part of consolidation. Preserve local recovery copies; a second-device/private backup is recommended before destructive device maintenance. No repository deletion is performed by this change.

Canonical owner projects: Fundamentals, Rift-suite, Sandbox, OCI-Provisioning (retain existing freeze unless separately authorized). External tools remain separate upstream dependencies; no repository merging or automatic runtime adoption. Further changes should use a private reviewed source storage location if needed, not publish device-specific modifications by default.

## 2026-12-17 — upstream-reference consolidation

The following owner forks had one branch, zero owner-only commits, tags, releases, PRs, open issues or Actions artifacts. Exact commit accessibility at public upstream was checked before removal. Existing Autonomous Steering and UHCI guidance is retained; Vietnamese professional editing 0.2.0 selectively incorporates original guidance from five sources. NLP datasets and models are references, not installed components. No runtime, schedule, credential, product direction or new policy changed. The 7 RDC alternative research forks and other device research forks remain outside this batch. LocalRDP local changes and its upstream origin are preserved; NOVA native build continues using the existing public upstream pin.

| Source | Pinned upstream | Disposition |
| --- | --- | --- |
| adaplanner | [haotiansun14/AdaPlanner@dba187601500](https://github.com/haotiansun14/AdaPlanner/tree/dba187601500e7d91fee5fd786a455aaa7988677) | Existing skill mechanisms preserved |
| Agent-S | [simular-ai/Agent-S@3ddeb5130800](https://github.com/simular-ai/Agent-S/tree/3ddeb51308000d7844c2cf69b4759f05f12b2df3) | Existing skill mechanisms preserved |
| agentless | [OpenAutoCoder/Agentless@5ce5888b9f14](https://github.com/OpenAutoCoder/Agentless/tree/5ce5888b9f149beaace393957a55ea8ee46c9f71) | Existing skill mechanisms preserved |
| agentskills | [agentskills/agentskills@83021e2be457](https://github.com/agentskills/agentskills/tree/83021e2be457a9b6679148719c1f6074f0ad975e) | Existing skill mechanisms preserved |
| android_world | [google-research/android_world@55ddaf5edc6f](https://github.com/google-research/android_world/tree/55ddaf5edc6f6c25673aed343907d5b9dca66f84) | Existing skill mechanisms preserved |
| computer-use-mcp | [cenglin123/computer-use-mcp@7b0aa991bcc2](https://github.com/cenglin123/computer-use-mcp/tree/7b0aa991bcc229ea6c7df033253a556256b755a4) | Existing skill mechanisms preserved |
| cua | [trycua/cua@38f3b05d693e](https://github.com/trycua/cua/tree/38f3b05d693e6bbce39fe38ee5795965a82c29bf) | Existing skill mechanisms preserved |
| do-ai-agents-know-when-a-task-is-simple-toward-complexity-aware-reasoning-and-execution | [eejyin/Do-AI-Agents-Know-When-a-Task-Is-Simple-Toward-Complexity-Aware-Reasoning-and-Execution@44e2bfd438a3](https://github.com/eejyin/Do-AI-Agents-Know-When-a-Task-Is-Simple-Toward-Complexity-Aware-Reasoning-and-Execution/tree/44e2bfd438a39ad81e6135851f5c691c61179460) | Existing skill mechanisms preserved |
| hermes-agent | [NousResearch/hermes-agent@ea9b257afd36](https://github.com/NousResearch/hermes-agent/tree/ea9b257afd36836e43ea3e4763e01ad586bc5082) | Existing skill mechanisms preserved |
| mini-swe-agent | [SWE-agent/mini-swe-agent@04d809ceab9d](https://github.com/SWE-agent/mini-swe-agent/tree/04d809ceab9df28f9adaed044884180159172930) | Existing skill mechanisms preserved |
| mobile-harness | [droidrun/mobile-harness@321868e6de64](https://github.com/droidrun/mobile-harness/tree/321868e6de647d68f9520e9a36da1fc67538c4c7) | Existing skill mechanisms preserved |
| mobilerun | [droidrun/mobilerun@4b9a33389165](https://github.com/droidrun/mobilerun/tree/4b9a333891656b9b23c36953ae10c890ed53e710) | Existing skill mechanisms preserved |
| reflexion | [noahshinn/reflexion@218cf0ef1df8](https://github.com/noahshinn/reflexion/tree/218cf0ef1df84b05ce379dd4a8e47f17766733a0) | Existing skill mechanisms preserved |
| voyager | [MineDojo/Voyager@55e45a880755](https://github.com/MineDojo/Voyager/tree/55e45a880755d0c8c66ca7fb5fe7962ac8974f89) | Existing skill mechanisms preserved |
| vietnamese-humanizer | [longhang2004/vietnamese-humanizer@1e01e7153fee](https://github.com/longhang2004/vietnamese-humanizer/tree/1e01e7153fee364a90d7530def259923908bb6a7) | Guidance synthesized in existing Vietnamese skill |
| viet-nhu-nguoi | [anhnx000/viet-nhu-nguoi@7a1c2fe61dc4](https://github.com/anhnx000/viet-nhu-nguoi/tree/7a1c2fe61dc4445222bb981a2a92bd857406508c) | Guidance synthesized in existing Vietnamese skill |
| vietnamizer | [finolabs/vietnamizer@ebbd36c6ef2f](https://github.com/finolabs/vietnamizer/tree/ebbd36c6ef2f66be80c6382cd29d1c6121272e80) | Guidance synthesized in existing Vietnamese skill |
| vn-humanize | [andyluu98/vn-humanize@f89dcace873b](https://github.com/andyluu98/vn-humanize/tree/f89dcace873bdb84fd5385c098c058eb8cc10326) | Guidance synthesized in existing Vietnamese skill |
| vietnamese-writer-skill | [thanhan-a17/vietnamese-writer-skill@67ca09840aed](https://github.com/thanhan-a17/vietnamese-writer-skill/tree/67ca09840aed2d2213c24c123cc680e26e24e3bd) | Guidance synthesized in existing Vietnamese skill |
| vilexnorm | [ngxtnhi/ViLexNorm@1070c6b9b008](https://github.com/ngxtnhi/ViLexNorm/tree/1070c6b9b00830fad278f48d9797df9ae1c942ac) | NLP/model research reference only |
| underthesea | [undertheseanlp/underthesea@f2ef9bf3ae51](https://github.com/undertheseanlp/underthesea/tree/f2ef9bf3ae51b64f50fe4755cb9e70ff95d3b8d1) | NLP/model research reference only |
| awesome-vietnamese-llm-dataset | [tuanone123/awesome-vietnamese-llm-dataset@b62c443988d7](https://github.com/tuanone123/awesome-vietnamese-llm-dataset/tree/b62c443988d7969eed718b247653244885b2d57b) | NLP/model research reference only |
| phogpt | [VinAIResearch/PhoGPT@92f7d303fda4](https://github.com/VinAIResearch/PhoGPT/tree/92f7d303fda43002f80a9afd2957ee663171b866) | NLP/model research reference only |
| LocalRDP | [charles-cty/LocalRDP@eb555fc9a8a2](https://github.com/charles-cty/LocalRDP/tree/eb555fc9a8a2c2b0afe44f7380470d26c66443c0) | Existing upstream dependency; no runtime change |
| termux-packages | [termux/termux-packages@f5d39ad3e57d](https://github.com/termux/termux-packages/tree/f5d39ad3e57d285142d824f88e55cf42c006faec) | Existing upstream dependency; no runtime change |

### Additional device research sources

These are upstream references, not newly deployed adapters or proof of device capability. Ray Desktop local checkout is retained; only its origin is migrated. The native NOVA Debian and Zenny child-session paths remain unchanged.

| Source | Pinned upstream | Disposition |
| --- | --- | --- |
| Ray-Desktop | [raydoomed/Ray-Desktop@88a52c8ca3c4](https://github.com/raydoomed/Ray-Desktop/tree/88a52c8ca3c48c91b5af73970dbd8c80b9b55171) | Child-session reconnect state and display geometry; local checkout retained |
| Anode | [skulitom/Anode@a8e8e8659198](https://github.com/skulitom/Anode/tree/a8e8e86591983f243e781778fee36e8a5d51fa67) | Adaptive text pacing and post-input screen settling; advisory only |
| PowerToys | [microsoft/PowerToys@a35304a9d679](https://github.com/microsoft/PowerToys/tree/a35304a9d6793f1f1ce02f0dbe28d5d86d8f3c26) | Window identity and region OCR; reference techniques only |
| chaquopy | [chaquo/chaquopy@8ee76a94ad9a](https://github.com/chaquo/chaquopy/tree/8ee76a94ad9afa54ec6efbe9e18b6e6a8aacd57e) | Embedded Python Java bridge alternative; no change to NOVA Debian runtime |
