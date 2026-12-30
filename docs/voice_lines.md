# Voice lines (DSP only)

Only the game's own recordings, processed with DSP. No AI audio, no voice cloning or imitation (CLAUDE.md).

## Facts to collect first (a hero has about 1,700-2,000 lines, MP3 44.1 kHz mono, ~120 kbps)
- File list: every `sounds/vo/<hero>/` file in the game index (`tools/vpk.py index --filter sounds/vo/<hero>/`), stored as
  `voice.files`. Files elsewhere in `sounds/vo/` with the hero's name are OTHER heroes talking about this one: never touch them.
- Which event file plays them (`voice.events`), and whether events name files that don't exist (don't create them).
- Every event has a fixed duration and events may not be edited: an effect with a tail must not make a file longer.
- Each original has a loudness curve (`m_pEnvelopeAnalyzer`, one point per 0.05 s) in its CTRL block; no phoneme data was
  found. The curve must survive the compile (see below).
- Pings and warnings are gameplay information: the words must stay clear (measure it: ASR word error rate on a sample).
- Extract the originals: `tools/vpk.py extract --filter sounds/vo/<hero>/ --out reference/game_voice --decompile` (step game_01_extract).

## Choosing the effect
- Render 5-10 test lines (ping, pain, kill, ability, long line) with several presets (`tools/voice/render.py in.wav preset.json out.wav`);
  the user picks by ear and types `/skin-next variant <number>`. Presets are JSON; every layer is optional and off when missing. Needed: seed, voice_db, tail_ms, fade_out_ms, peak_ceiling_dbtp.
  Layers: `voice` (pitch, formant, chorus, shimmer), `metal` (comb, ring), `shush` (whisper), `outer`
  (choir, haze, ghost, echo, space). A layer needs only its level; `render.py --help` lists what it uses for the rest. Same input + same preset = same bytes.
- Deep voices: lowering the pitch by itself blurs short names. What helped: `keep_highs_hz` (consonants from the original), `crisp` pitch mode, octave
  layers low-passed (`high_cut_hz`), and `duck_db` (echo and hall step back while the voice speaks). Test clarity on about 10 pings with a small recognizer, under a minute.
- One in-game test of one compiled line before the full batch.

## Batch
- Run the batch in the background: it can take longer than one command may. Cut off: the same command with `--resume`.
- `tools/voice/batch.py --skin H/S --out <test folder>` renders everything with `voice.preset` plus per-line tweaks: the tail fits the
  free space after the speech (at most +150 ms), the fade never starts inside the speech, limiter ceiling -1.8 dBTP, lines under 0.4 s
  measured padded and peak-matched. Without `--out` they go to `voice.masters`; what is there is only replaced with
  `--force`. A run that was cut off goes on with `--resume`.
- The compiler's MP3 encoder raised peaks by up to 2.5 dB: measure the DECODED compiled file, lower the ceiling of each file that ends
  above -1 dBTP by the overshoot + 0.3 dB (`voice.ceiling`, per file), render those again, repeat until all pass.
- Targets: length unchanged; loudness = original +-1 LU; true peak <= -1 dBTP after encoding; loudness curve present in
  every line; size at most 1.2x the original `.vsnd_c` total; short lines as clear as in the original.

## Compile
- Source = WAV master; `tools/compile.py ... --encoding voice` writes `<addon>/sounds/vo/encoding.txt` (MP3 VBR 128-160 kbps, envelope RMS
  50 ms, threshold 0.01). That brings back the loudness curve (correlation 0.9996 with the game's). An MP3 source is stored unchanged but gets
  no curve; a `.vsnd` file is not a valid source. Put `encoding.txt` only in the voice folder so it can't change other sounds.
- Then docs/compile_pack.md. Expect about 150 MB more in the VPK, over 10 minutes for the first render of all lines, about 75 s for a full compile
  and about 4 rounds of lowering ceilings.
- Peak rounds: a small script in the skin's source/scripts/ decodes the compiled files, lowers the ceilings and lists the lines to redo. Remember results by
  file content, so only changed lines are measured again.
