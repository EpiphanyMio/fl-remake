# Lite 1.2 execution guide

Use Python 3.11+ with existing NumPy, SciPy and FFmpeg on PATH for preparation. The builder uses Python 3.11+ standard library only. Commands below assume the script directory and example paths. Substitute confirmed values. When audio and build machines differ, transfer the **entire prepared job** privately and run the builder on the computer with the installed template.

## Inspect and confirm

```sh
python3 prepare.py inspect --source input.wav --rights-confirmed
```

Use the rights flag only with explicit authorization. Supply a complete local recording. Prefer mono or stereo WAV. The existing FFmpeg decoders also accept FLAC, MP3, M4A, AIFF, OGG and Opus. Decoding selects the first audio stream, converting to stereo 44.1 kHz float32. Resampling and mono channel conversion can change sample values or gain. Exact comparisons use that decoded timeline.

For aligned files, use the same inputs at inspection and preparation. Repeat `--stem Label=path.wav` up to six times. Use distinct, complete lanes with the same start and duration. The same path, hard link, or byte-identical copy under a different name cannot be used twice, including as both a reference and a stem. The check does not identify re-encoded or otherwise edited duplicates. An optional `--source mix.wav` is comparison A only. Never include a full mix among its component lanes. For an existing authorized separator, export synchronized WAVs without trimming leading silence or tails and supply those files as stems. Any stem selection bypasses the split. A one-frame length difference pads only the shorter end. Larger differences stop preparation. Check alignment yourself because equal lengths cannot prove synchronization.

Scores are normalized onset autocorrelation peaks around 40–240 BPM. Silence, sparse transients, half/double time and changing tempo can give absent or ambiguous results. The scores are not probabilities. Confirm the grid across the start, middle and end. Never silently choose a candidate. Require fixed 4/4, first downbeat at frame zero and 40–300 BPM with at most three fractional digits. Stop on an offset pickup or variable grid. Do not trim or guess.

## Prepare one fresh job

```sh
python3 prepare.py prepare --source input.wav --layers hpss --segments transient --bpm 120 --grid-confirmed --rights-confirmed --output Session01
```

Alternatively, for stems with a supplied comparison mix, inspect first and then prepare a different job.

```sh
python3 prepare.py inspect --source mix.wav --stem A=a.wav --stem B=b.wav --rights-confirmed
python3 prepare.py prepare --source mix.wav --stem A=a.wav --stem B=b.wav --segments bar --bpm 120 --grid-confirmed --rights-confirmed --output Session02
```

### Single-mix layer choice

| Option | Lanes | Use |
| --- | --- | --- |
| `--layers raw` (default) | Source | Keep the entire mix together. |
| `--layers split` | Low, Residual | Preserve the original continuous 220 Hz one-pole low-pass crossover and complementary remainder. |
| `--layers hpss` | Tonal, Transient | Adjust sustained textures and short attacks independently, even when they overlap in frequency. |

HPSS uses a 2,048-frame Hann STFT with a 512-frame hop. Medians across 17 time frames and 17 frequency bins estimate sustained and broadband energy. A squared soft mask derived from combined stereo magnitude weights both channels equally. Normalized overlap-add reconstructs Tonal. Transient contains everything left after subtraction, including ambiguous sounds. Expect leakage, especially for changing tones, sustained noise and edges. Neither split identifies instruments or isolates voices. No models or network are used.

HPSS uses disk-backed lanes and processes 96 hops per batch with neighboring frames for context. Only the recording boundaries use zero padding. Silent sources or fewer than 2,048 decoded frames stop HPSS preparation. A ten-minute processing limit is checked between batches. Retry with raw or the crossover when appropriate. No automatic substitution or truncation occurs.

Both splits subtract the stored first lane from the decoded source. Low uses a 24-bit grid. Tonal uses that grid where the source sample is on it. Float32 rounding can leave a small difference. Preparation rejects a dry sum exceeding 0.000002 absolute deviation. Only the two lanes play.

### Independent cut choice

- `--segments bar` is the default. `transient` examines 10 ms energy rises across channels and lanes, allowing one additional shared cut per bar near a strong rise. Cuts snap to sixteenth subdivisions with at least a beat on each side, except for the final fractional grid rounding. Quiet bars can remain whole.
- One sample and one fixed root trigger per region per lane. Timing uses 96 ticks per quarter and absolute frame boundaries to avoid cumulative drift. Sample boundaries use exact integer milli-BPM arithmetic, rounding a half sample to the even frame (e.g. one 230.4 BPM bar is 45,938 frames). A job made by an older candidate at such a boundary may need preparation in a fresh folder. The final WAV ends at the actual last frame. Its trigger ends at the covering tick. There is no stretch, fade, normalization or added music. Hard cuts, sampler envelopes and DAW timing may affect playback.
- Maximum 30 minutes and 4,094 sampler channels across all lanes. If transient mode exceeds the budget, retry bar mode. If still over budget, use fewer complete lanes or a supplied complete mix. Never drop the tail or change tempo to fit. Allow about 20 MiB per minute per decoded stereo stream plus scratch, layers, comparisons, the sample bank and temporary and final archive copies. Large jobs can require many GiB.

Review `song.json`, `events.json` and `work/input.json` for labels, source SHA-256 values, grid, analysis, padding, frame ranges, clip hashes and dry peak. Compare `work/ref.wav` (A, decoded reference or stem sum) and `work/dry.wav` (B, unity sum reread from the slices) one at a time at safe levels. A separately supplied mix can differ from the stem sum. Investigate high peaks and unexpected deltas. Neither WAV is an FL export. `work/prepared.json` records the preparation checkpoint. Its pending state is historical once `work/build.json` exists.

## Build and package

Use only the user's genuine installed FL Studio 20 Basic.flp. The provenance flag requires actual confirmation. Structural checks cannot authenticate ownership. For discovery, run the following without template confirmation. It exits pending and reports the selected path or asks for an explicit one.

```sh
python3 build_flp.py --job Session01 --rights-confirmed
```

Discovery checks fixed paths under FL Studio 20's macOS application resources, the user's Documents/Image-Line/FL Studio and Windows Program Files/Image-Line/FL Studio 20/Data. Pass `--data "/installed/FL/Data"` to limit lookup to that root. Candidate subfolders are Templates/Minimal, Templates and Projects/Templates/Minimal. Multiple matches require an explicit choice. No recursive search or downloads. After verifying the actual path, run

```sh
python3 build_flp.py --job Session01 --template "/installed/FL/Data/Templates/Minimal/Basic.flp" --confirm-local-template --rights-confirmed
```

The writer targets only the inherited FL20 Basic event layout, including 96 PPQ, known sampler block, 500 playlist track records and mixer inserts. Other versions, modified templates and layouts can fail. Do not patch around a rejection. Missing or incompatible template means exit 2 and **native build pending**. Retry on a compatible installation using the untouched prepared job. For manual recovery only, place each WAV on its labeled lane at its manifest start frame divided by 44,100 seconds.

Lite 1.1 inspect and prepare arguments retain raw/bar defaults. Build now requires explicit template confirmation and a fresh 1.2 preparation with comparison files and hashes. Leave previous jobs intact. Hashes detect changes within a trusted local workflow. They do not authenticate untrusted jobs. Never edit the prepared files before building.

## Acceptance gates

1. **Offline preparation** requires contiguous full lane coverage, identical slice readback, valid source inventory and an inspected A/B. Unconfirmed rights or timing, duplicate inputs, malformed banks and existing outputs must stop the affected stage.
2. **Structural candidate** requires exit 0, local editable `publish/Remake.flp` (absolute sample paths), `work/Remake.flp` (internal basename-only packaging source, do not open by itself), `work/build.json` and `Remake.zip`. Open `Remake.zip` directly in FL Studio on the receiving machine; the native project and all WAVs are at its root. Do not extract the old relative-layout package or rely on the original job directory. The receipt includes SHA-256 for the native archive and every member, and separate local source provenance/A/B hashes. Keep `work/ref.wav` and `work/dry.wav` as separate comparisons, not playback samples in the native archive. Patterns group up to four bars per lane. Check the receipt counts and hashes. The builder decodes written events and verifies ordered sample paths, tempo, notes, playlist placement and routing.
3. **Native acceptance** remains pending until a licensed operator opens the native ZIP directly on the target installation, checks missing files, Song mode, tempo, lane solos, mixer labels, trigger boundaries, peaks and tail, saves a new revision and reopens it. Export a separate dry WAV and compare aligned start, middle, end, level and duration against B. Record FL version, relinks, saved project and render evidence. A successful parser check cannot establish playback, portability across machines or render quality.
