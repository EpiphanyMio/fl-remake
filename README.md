# FL Remake

**A free AI-agent skill for editable FL Studio sample production.**

[简体中文](#简体中文) · [Free edition on Agensi](https://agensi.io/skills/fl-remake-lite) · [Pro release updates](https://agensi.io/creators/epiphanymio)

FL Remake Lite turns a complete recording you made or are authorized to edit, or up to six synchronized supplied stems, into an editable FL Studio 20 sample-project candidate. It focuses on repeatable preparation and arrangement, not generation or transcription of missing music.

## What Lite does

- Inspect timing and suggest BPM candidates for confirmation.
- Create synchronized bar-level or coarse transient-aware sample events, including the complete tail.
- For one authorized mix, optionally create complementary Low/Residual or Tonal/Transient layers. These are editing layers, **not isolated instruments or vocals**.
- Assemble full-length FLP candidates with independent lanes, sampler triggers, playlist placement, and mixer routing using a compatible, genuinely installed FL Studio 20 Basic template.
- Package the candidate and its samples in a portable ZIP, with source provenance, integrity checks and an offline A/B comparison.

The source files are unchanged. No audio source, model weights, proprietary template or DAW is included.

## Lite and Pro

| | Lite (free) | Pro (planned subscription) |
|---|---|---|
| Sample workflow | Basic sample arrangement | Advanced sample editing and detailed events |
| Synthesizer | — | Editable oscillator, filter, envelope and modulation design |
| Quality control | Basic dry comparison and integrity | Detailed render diagnostics and scoped revisions |
| DAW and models | FL Studio-focused | Additional DAW/model workflows after verification |
| Updates | Slower, stability-focused | Regular feature releases and expanded compatibility |

Pro source is not in this repository. **The Pro listing is not live yet**; follow [the creator's Agensi page](https://agensi.io/creators/epiphanymio) for the future direct link. No subscription is required for the Lite edition.

## Getting started

1. Open [SKILL.md](SKILL.md) in a tool-enabled AI agent with local file and command access.
2. Read the [workflow guide](references/workflow.md). Install/confirm Python 3.11+, NumPy, SciPy, FFmpeg, and a compatible licensed local FL Studio 20 Basic template (96 PPQ).
3. Give the agent your own or authorized recording or aligned stems, confirm the tempo and downbeat, and select a fresh output directory. The agent will inspect, prepare and build the FLP when the compatible template is available.
4. Open the project in FL Studio, check sample paths, timing, playback and export. A structural build is not a native playback guarantee.

This GitHub snapshot is **1.2.0 release candidate**. Offline tests passed on macOS, including complementary audio-layer reconstruction and structural ZIP validation with a synthetic non-native fixture. Native FL Studio opening, portability and export still require licensed-machine validation. Agensi's current public release is 1.1.0 until the upgrade is reviewed.

## 简体中文

**FL Remake Lite：面向 AI Agent 的免费 FL Studio 基础采样工程 Skill。**

提供自己创作或有权编辑的完整音频，或者最多六条已对齐音轨，帮助 Agent 完成 BPM 检查、分层、切片、编排、FLP 候选工程生成及打包。可选择低频/剩余层或持续音/瞬态层的基础拆分，但这不是专业人声与乐器源分离。

- **Lite 免费版：** 基础 Sample 工程、可编辑采样触发、小节和粗粒度瞬态切分、工程及音频打包、基本离线 A/B 对比。稳定优先，更新节奏较慢。
- **Pro 规划订阅版：** 更高级的 Sample 工作流、精细事件编辑、合成器参数化音色设计（非采样）、详细质检和局部修订，以及经过验收之后的更多 DAW 与模型支持。持续推出新功能。

使用时请阅读 [SKILL.md](SKILL.md) 和 [操作指南](references/workflow.md)，使用已授权音频及本机合法安装的兼容 FL Studio 20 Basic 模板。无兼容模板时不会谎称生成了可用原生工程；也不会联网获取歌曲、补全缺失的受保护音乐或承诺完美复刻。

当前 GitHub 版本为 1.2.0 候选版，已通过 Mac 离线验证；原生 FL Studio 的打开、播放、保存与导出仍待实机测试。现有 Agensi 正式免费版为 1.1.0。

[Agensi 免费版](https://agensi.io/skills/fl-remake-lite) · [Pro 发布动态（作者主页）](https://agensi.io/creators/epiphanymio)

Pro 尚未正式上架，届时会在这里补充其直接商品链接。该仓库只包含 Lite 源码。
