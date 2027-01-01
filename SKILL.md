---
name: fl-remake-lite
description: Turn a complete authorized recording or up to six synchronized stems into an editable FL Studio 20 sampler project with portable Sounds, dry comparison and local build evidence.
summary: Build an editable FLP from supplied audio using a compatible user-installed Basic.flp.
version: 1.2.0
---
# FL Remake Lite

Deliver a full-length, locally built FLP and sample bank when the native template gate passes. Each lane has sampler triggers, playlist patterns and a mixer insert. The user can rearrange patterns, move or mute triggers and edit the supplied samples. The free workflow includes timing inspection, optional Tonal/Transient or Low/Residual layers, coarse cutting, packaging and offline verification.

## Operating sequence

1. Read [the execution guide](references/workflow.md). Confirm explicit permission to process the complete local audio, the input selection and a fresh job folder. Keep sources, previews and packages private. Sharing requires separate authorization. Never fetch music, infer missing sections, work from a title, download models or supply proprietary templates.
2. Run the read-only inspection first. Report candidates and uncertainty. Obtain the actual fixed 4/4 tempo, frame-zero downbeat and common start confirmation. Pause if the user cannot establish the grid. Preserve the complete recording including its tail.
3. For one mix choose `raw` (default), `split` (Low/Residual crossover) or `hpss` (Tonal/Transient). Prefer existing synchronized stems when supplied. Choose bar cuts or a modest extra cut near a strong transient. Run preparation and review duration, lane count, peaks, frame spans and dry comparison. The reference never plays alongside the lanes.
4. Verify the origin of the installed FL20 Basic template with the user. Run the builder. Success requires the locally editable publish/Remake.flp, internal packaging FLP, a verified native Remake.zip with root-level WAVs and the local build receipt. Open the ZIP directly in FL on another computer; do not open the internal packaging FLP alone. Keep the A/B WAVs separate. If the template is missing or incompatible, report **native build pending** with the exact next command. Retain the prepared folder for retry. Never count preparation or manual import as a completed FLP.
5. Report the actual environment, authorization, input mode, confirmed grid, clip count, package location and checks. Distinguish structural results, real native open, save/reopen and real export. Report each untested stage explicitly. Do not launch a DAW without authorization.

## Scope and delivery

Lite edits recordings. HPSS estimates sustained content and attacks with a shared stereo mask. The legacy crossover separates by frequency. Both splits reconstruct the decoded source at float precision and can leak content across lanes. Neither isolates voices or instruments. Sampler triggers carry no pitch transcription. Finer event editing, synth fitting, iterative revision and mix checks, Logic delivery and multi-model certification belong to the Pro scope. No certification or sound-match percentage is implied.

The two scripts are standalone text programs with an explicit on-disk job contract. When delivered through tool context, run each unchanged from a transient local file and remove that copy afterward. Never place skill code, tests or templates in a project. Use literal arguments and separate paths. No installs or network access are needed in a provisioned environment. If execution is unavailable, explain the missing capability and give the commands without claiming output.
