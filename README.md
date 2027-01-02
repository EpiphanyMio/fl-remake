# FL Remake

**A free AI-agent skill for editable FL Studio sample production.**

[中文简介](#中文简介) · [Free edition on Agensi](https://agensi.io/skills/fl-remake-lite) · [Pro on Agensi](https://agensi.io/skills/fl-remake-pro)

Turn a complete recording you made or are authorized to edit, or up to six synchronized supplied stems, into an editable FL Studio 20 sample project. FL Remake Lite focuses on repeatable preparation and arrangement, not generating or transcribing missing music.

## What Lite does

- Inspect timing and suggest BPM candidates for confirmation.
- Create synchronized bar-level or coarse transient-aware sample events, including the complete tail.
- Optionally create complementary Low/Residual or Tonal/Transient editing layers (not isolated instruments or vocals).
- Build a full-length FLP with sampler triggers, playlist patterns and mixer routing using a compatible, genuinely installed FL Studio 20 Basic template.
- Deliver a native zipped loop package, local build receipts and offline A/B WAVs.

The input audio is unchanged. No audio source, model weights, proprietary template or DAW is included.

## Current GitHub preview: 1.2.0 RC3

On a licensed Windows FL Studio 20.9.2.2963 installation, the exact RC3 scripts produced a two-lane, 12-slice original calibration fixture that opened, saved as, reopened and rendered. A native ZIP moved to a separate folder with the original job temporarily unavailable also rendered byte-identically to the original and saved-as project. The path fix uses absolute paths in the local FLP and basename references inside the native ZIP.

**This is a release candidate, not a universal audio fidelity guarantee.** The fixture showed about 3 dB lower native output, localized deviations at some slice boundaries, and extra near-silent export tail. Human listening, other FL versions, independent-host portability, Logic Pro and other model compatibility are not certified. Agensi now offers the free Lite 1.2.0 release.

## Lite and Pro

| | Lite (free) | Pro (early access, $9/month) |
|---|---|---|
| Sample workflow | Basic sample arrangement | Advanced sample editing and detailed events |
| Synthesizer | Not included | Editable oscillator, filter, envelope and modulation design |
| Quality control | Basic dry comparison and integrity | Detailed render diagnostics and scoped revisions |
| DAW and models | FL Studio-focused | Additional DAW/model workflows after verification |
| Updates | Slower, stability-focused | Regular feature releases and expanded compatibility |

Pro source is not in this repository. **[Pro 1.4.1 Early Access](https://agensi.io/skills/fl-remake-pro) is now available at $9/month.** No subscription is required for Lite. Native fidelity, Logic Pro and other model support are not universally certified; the advanced workflows remain early access.

## Getting started

1. Provide [SKILL.md](SKILL.md) and its companion files to a tool-enabled AI agent with local file and command access.
2. Read the [workflow guide](references/workflow.md). Requirements: Python 3.11+, NumPy, SciPy, FFmpeg, and a compatible licensed FL Studio 20 Basic template (96 PPQ).
3. Supply your own or authorized recording or aligned stems, confirm a fixed 4/4 tempo and frame-zero downbeat, and choose a fresh output directory.
4. Open the built local FLP or the native ZIP directly in FL Studio. Check sample paths, timing, playback and export on your own installation. Compare the native render with the dry WAV before calling it finished.

## 中文简介

**FL Remake Lite：面向 AI Agent 的免费 FL Studio 采样工程 Skill。**

提供自己制作或有权编辑的完整音频，或最多六路同步分轨，由 Agent 完成 BPM 检查、基础分层、按小节或粗粒度瞬态切片、排列、可编辑 FLP 构建及便携打包。低频/残余和持续音/瞬态属于互补编辑层，并非专业人声或乐器分离。

**当前 GitHub 预览版 1.2.0 RC3：** 已在 Windows FL Studio 20.9.2.2963 使用原创校准素材验证双轨、12 个切片的工程打开、另存、重开和实渲；原项目目录临时移走后，独立目录中的原生 ZIP 渲染与本地原工程输出逐字节一致。该版本仍存在约 3 dB 音量偏差、局部切点差异和额外近静音尾部，尚未完成真人试听及其他 FL 版本、Logic Pro、其他模型的认证，不承诺完美复刻。

- **Lite 免费版：** 基础 Sample 流程、可编辑工程、粗粒度切片、便携包和离线 A/B；稳定优先。
- **Pro 付费抢先体验版（$9/月）：** 高级 Sample、细粒度事件编辑、独立合成器音色设计、详细质检和持续更新；新增 DAW 与模型支持须经验证。

使用前阅读 [SKILL.md](SKILL.md) 与 [操作指南](references/workflow.md)，准备合法安装的兼容 FL Studio 20 Basic 模板。没有兼容模板时不声称已生成可播放原生工程。仅处理实际提供且有权编辑的音频，不补全缺失音乐。

[Agensi 免费版](https://agensi.io/skills/fl-remake-lite) · [Pro 1.4.1 抢先体验版](https://agensi.io/skills/fl-remake-pro)

Agensi 已上线 Lite 1.2.0（免费）和 Pro 1.4.1（抢先体验，$9/月）。Pro 的原生音频保真、Logic Pro 及其他模型兼容性尚未全面认证。本仓库只发布 Lite 源码。
