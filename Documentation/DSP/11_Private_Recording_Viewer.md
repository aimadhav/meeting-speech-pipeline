# Private, overlap-aware recording viewer

The uploaded recording was processed locally on 17 October 2026. The original
MP3 was not modified or sent to a remote speech/AI service. Additional public
model weights and isolated Python dependencies were downloaded for local use.

## Delivered recording

- Duration: 307.42 seconds (5:07); original MP3 is stereo, 44.1 kHz.
- Processing copy: 16 kHz mono PCM16, kept separately from the original.
- Recognition: local faster-whisper base.en, CPU int8, with word timestamps.
- Public model revision: `3d3d5dee26484f91867d81cb899cfcf72b96be6c`.
- Recognized words: 943, each assigned to at most one transcript row.
- Sherpa: 53 rows, nine estimated acoustic groups, eight overlap passages.
- Nemotron alternative: 56 rows, five estimated groups plus unassigned words,
  five overlap passages. The additional unassigned rows explain why this view
  has more rows than its raw diarization timeline.

Neither speaker count is ground truth. Short activity groups may be spurious,
and one real speaker may have been fragmented across labels. No real names were
inferred, and no manually labelled reference exists for this recording. No DER
or WER accuracy claim is made.

## Page and files

The private, git-ignored result folder is `data/listening-room/garyvee/`:

- `index.html`, `viewer.css`, `viewer.js`: the generated listening page.
- `audio.mp3`: an unchanged playback copy of the user's recording.
- `transcript.json`: timestamped rows for both speaker-model variants.
- `recognized-words.json`: raw local-recognizer word timestamps.
- `speaker-timelines.json`: the two unmodified estimated speaker timelines.
- `provenance.json`: input/model hashes and actual processing configuration.
- `overlap-preview.jpg`: visual proof of stacked, simultaneously highlighted rows.
- `listening-room.zip`: portable page, audio, transcript and instructions only;
  processing metadata and diagnostics are excluded.

The page supports search, voice filtering, an overlap-only view, precise turn
timestamps, seekable audio, playback speed, follow-playback scrolling, text
export, and explicit comparison of the two estimated speaker timelines.

## Word alignment is not source separation

The recognizer decodes the mixture once, rather than transcribing the same
overlapping audio repeatedly for each speaker. A pure alignment service compares
each recognized word's time interval with speaker activity and assigns the word
to the greatest overlapping speaker coverage. Duplicate regions of the same
speaker cannot inflate coverage: the service measures their interval union.

When multiple voices intersect a word, or timing coverage is weak, its row is
marked attribution-uncertain. A word with no matching speaker remains unknown.
A secondary speaker without recovered words stays visible as a separate row
with an explicit unresolved-text message. The dominant transcript is never
copied onto that secondary row.

This can still assign a word to the wrong speaker; temporal overlap alone cannot
identify which person uttered a word in a mixed recording. Both stacked rows
represent estimated activity, not proof that all simultaneous words were
successfully recognized. Their individual start/end times remain visible.

## Architecture and verification

`src/recording_viewer/` contains isolated DTOs, the timestamped-transcriber
protocol, a mock adapter, the optional faster-whisper adapter, typed external
configuration, module errors and pure alignment/grouping services. Domain logic
does not import DSP or AI implementation classes. The composition script adapts
the existing DSP payload into the viewer's timestamp DTOs.

The adapter consumes canonical PCM samples directly, avoiding a redundant PyAV
codec pass (the installed PyAV release removed an argument expected by this
recognizer version). Inference uses explicit existing local model weights and
never auto-downloads a model.

The loopback preview server supports HTTP byte ranges. This is essential:
the ordinary Python static server allowed playback but exposed a zero-length
seekable range in the browser, so clicking timestamps initially failed. The
specialized server now returns correct 206/416 responses and exposes the full
307.42-second seekable range. It serves an allowlist of presentation assets,
not arbitrary project files or processing metadata.

Browser checks verified search, empty results, alternative-model switching,
actual audio playback, full-duration seekability, vertically stacked overlap
rows, and both corresponding rows highlighted at the same paused instant
(approximately 30.11 seconds). The page was visually inspected at the available
narrow and desktop browser sizes; no horizontal overflow was observed in the
desktop check. JavaScript syntax and Git whitespace checks passed.

Final full-suite verification: **194 tests passed**, including opt-in real-model
DSP/Whisper integrations. Artifact checks also confirmed unchanged original
audio bytes, all 943 recognized words conserved in each timeline variant,
valid turn bounds and an intact portable ZIP containing only the six declared
presentation/audio files.

Run isolated/real integration verification with the appropriate installed
Python environment:

```powershell
python -m pytest -q
$env:RUN_REAL_DSP = "1"
python -m pytest -q
```

Build or resume processing with:

```powershell
python scripts/build_recording_viewer.py --config configs/recording_viewer.json
python scripts/build_recording_viewer.py --build-only
python scripts/serve_recording_viewer.py --directory data/listening-room/garyvee --port 5095
```

Expensive intermediate stages are reused for the same source recording. Use a
fresh output directory when changing model/decoding settings; caches are not an
automatic cross-configuration experiment manager. The user's unrelated app
changes, default DSP backend and protected beginner explainer were preserved.
