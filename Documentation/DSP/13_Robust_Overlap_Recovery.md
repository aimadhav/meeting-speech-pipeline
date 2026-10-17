# Overlap-aware transcription: implementation, mathematics and demo

## What this change does

The listening room now has an experimental **Nemotron + overlap recovery**
variant. It preserves the original mixed-audio transcript for comparison and
replaces words only inside overlap windows that pass explicit engineering gates.
It does not claim to recover every interruption, identify real people, or produce
a verified meeting record.

All recording inference stays local. No API key, remote transcription endpoint,
OAuth, Zoom integration or paid service is involved. Optional model downloads
happen only through an explicit setup command, never during an upload.

## The pipeline

```text
Original media (preserved unchanged)
  → decoded 16 kHz mono PCM working copy
  → Nemotron speaker-activity timeline
  → full-recording Whisper baseline with word timestamps
  → distinct-speaker overlap detection
      ├─ ordinary speech → existing baseline alignment
      └─ overlap → bounded context crop, excluding third context speakers
          → two-source SepFormer separation
          → signal sanity checks inside overlap core
          → bandwidth-matched voice embedding comparison
          → one-to-one assignment to clean speaker references
          → independent Whisper recognition of each separated track
          → recognition confidence / duplicate-text checks
          ├─ pass → substitute only this ownership core
          └─ fail → preserve uncertain mixed transcript and unresolved rows
  → original and recovery variants, stacked simultaneous rows, audit decisions
```

The original MP3/stereo recording is not overwritten. The existing pipeline
still produces a Sherpa comparison timeline; Nemotron is now the default view.

## Why diarization alone cannot solve this

For a mono overlap, the microphone signal is approximately

`x[n] = s_A[n] + s_B[n] + noise[n]`.

Diarization estimates the activity of A and B. Those labels do not provide
the separate waveforms `s_A` and `s_B`. Feeding the same mixture twice to a
recognizer is not independent evidence of two people's words.

A separator estimates two waveforms. Its output order is arbitrary: track zero
can be A in one clip and B in the next. Therefore every overlap needs its own
speaker assignment. We never assume output-channel identity is permanent.

## Timeline and boundary ownership

A sweep line counts active **distinct speaker IDs**. Duplicate intervals from
the same speaker do not become false overlap. Endpoints that merely touch do not
overlap. Exactly two simultaneous speakers can use this separator. Three or more
are recorded as unsupported instead of being forced into two outputs.

Each overlap is split into disjoint cores of at most six seconds, with up to one
second of context on either side. Context stops before a third speaker enters.
Very short cores remain explicitly skipped. Context is used for inference, not
as a second owner of transcript words.

A word belongs to a core if

`core_start ≤ (word_start + word_end)/2 < core_end`.

The half-open rule prevents adjacent cores from both owning the same timed word.
It is used for removing baseline words and selecting replacement words. Actual
word timestamps are retained, even when a word extends slightly across a core
boundary. Recognition jitter can still cause omissions or repetitions; the
original transcript remains available to review these cases.

## Separation and sample rates

The selected, pinned `speechbrain/sepformer-libri2mix` checkpoint expects **8 kHz**
input. Its own model card specifies this; it is not a 16 kHz checkpoint.
We antialias/downsample only the separator's input and upsample its outputs back
to 16 kHz for recognition and session-time alignment. Upsampling does not restore
lost high frequencies.

Voice references and separated tracks are compared at the same effective
bandwidth: both receive the same down/up sampling before embedding extraction.
Comparing narrowband separated audio against untreated wideband references can
make voice matching less reliable. Shared gain and exact sample counts are
preserved; no per-track peak normalization disguises weak output streams.

## Voice references and assignment

Enrollment uses only timeline regions with one active speaker, guarded by 150 ms
at each boundary. References are two seconds long, spread over the recording,
with at most five per speaker and at least two required. These are anonymous,
session-local references, not registered personal voiceprints.

For an embedding vector `v`, normalize it as `u = v / ||v||`. Average normalized
reference vectors and normalize the average to obtain that speaker's prototype.
Cosine similarity is `c(u, p) = uᵀp`, between -1 and 1. It is **not** a percentage
probability that the speakers match.

Evaluate both possible one-to-one assignments of two tracks to two speakers and
choose the assignment with the largest total cosine score. Each assigned track
must independently exceed the configured absolute cosine and its margin over the
other candidate speaker. A good sum cannot hide one ambiguous track.

Short overlap-only embeddings proved unstable in experiments. Matching therefore
uses each separated track's allowed context as well, while signal checks use the
actual overlap core. The current embedding adapter uses TitaNet-small. A trial
with CAM++ showed a large short-reference versus long-clip discrepancy on this
recording; it was not retained for the recovery path. This is a local engineering
choice, not a universal model ranking.

## Gates before any replacement

All thresholds are external in `configs/overlap_recovery.json`.

| Check | Why it exists |
| --- | --- |
| Exact length/rate, finite samples, exactly two outputs | Reject invalid provider responses |
| Minimum per-track RMS and secondary energy ratio | Do not transcribe silence as a second voice |
| Maximum absolute cross-track correlation | Reject near-identical copies of the dominant voice |
| Mixture reconstruction sanity check | Reject outputs inconsistent with the observed signal |
| Minimum cosine and per-track cosine margin | Do not invent a speaker identity for an ambiguous track |
| Both tracks recover words inside the core | Do not call one recovered voice a two-voice success |
| Minimum individual and mean word probability | Reject weak recognition results |
| Segment no-speech, log-probability and repetition checks | Reduce recognition on silence/noise and looping text |
| Long near-identical cross-track transcripts | Detect likely voice leakage / duplicate recognition |

The reconstruction check fits gains by least squares: find `a, b` minimizing
`||x − a*y_A − b*y_B||²`, then compare mixture energy to residual energy in dB.
This is not reference SI-SDR and does not prove correct separation. Even two
wrong streams can reconstruct the mixture.

Cosine, RMS, ASR probability and reconstruction checks are **heuristics**, not
calibrated correctness guarantees. A fluent wrong transcript may still pass.
Legitimate simultaneous repeated phrases can be conservatively rejected. A
single low-confidence word currently rejects the whole window. The design favors
not falsely attributing speech over maximum recovery coverage.

## Canonical contract additions

Existing callers remain valid through optional/defaulted fields:

- `TranscriptWord.probability: float | None = None` (validated within [0, 1]).
- `AlignedTurn.transcript_source = "mixed_asr"` or `"separated_asr"`.
- `AlignedTurn.speaker_source = "diarization_timing"` or `"voice_embedding"`.
- Presentation JSON schema version 2 adds `default_backend`, `recovery`, and the
  optional `overlap_recovery` variant. Original `sherpa` and `nemo_native` variants
  remain present. `word_count` at the document root describes baseline ASR; the
  UI recomputes the displayed count for the selected variant.

Additional frozen DTOs are `RecoveryWindow`, `SeparationOutput`, `AttributedWord`,
`WindowReport`, and `RecoveryResult`. Provider protocols are `SpeechSeparator`,
`VoiceEmbedder`, and `ArrayTranscriber`. Domain services never import concrete
providers or private DSP internals. The build script is the composition root.

This is the listening-room transcription path. No change to the shared
`AudioClipPayload` or the AI-layer orchestrator is required. Future AI ingestion
of recovered text must preserve these speaker/provenance decisions rather than
flattening simultaneous words into an invented sequential conversation.

## Failure isolation, storage and caching

The separator runs in a separate CPU environment and a bounded subprocess, with
an offline environment, local pinned weights and manifest integrity checks.
Checkpoint loading uses tensor state dictionaries with `weights_only=True`.
The inspected model architecture YAML is a trusted installation asset, never an
uploaded configuration. No remote Python or custom model file is imported.

Maximum overlap length, number of inference windows and per-worker timeout are
configured. Uploads retain their existing queue/size/duration/whole-job timeout
limits. Per-stage signatures include source identity, policies and model
fingerprints; recovery also fingerprints its service code and worker. Changing
those inputs invalidates the affected cache. A stale `--build-only` request
fails explicitly rather than relabelling old output as a new experiment.

`overlap-recovery.json` retains private window decisions, numerical metrics,
accepted attributed words and effective policy. The web JSON exposes decisions,
not local model paths or embedding vectors. Raw temporary separator tracks are
discarded; controlled evaluation keeps its known-source arrays privately under
`data/overlap-evaluation*`. No generated audio/results/models are committed.

If setup is missing or a worker fails, a recording can still reach the original
baseline view. The failure appears in the recovery decision log. Missing speaker
references never cause a nearest-speaker guess. Disabling recovery or having no
overlap requires no separator initialization.

## Running and testing

From the repository root in PowerShell, create a separate Python 3.12 environment:

```powershell
python -m venv models/separation-runtime
& ./models/separation-runtime/Scripts/python.exe -m pip install torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cpu
& ./models/separation-runtime/Scripts/python.exe -m pip install -r requirements-overlap-recovery.txt
& ./models/separation-runtime/Scripts/python.exe scripts/setup_overlap_separator.py
& ./models/dsp-test-runtime/Scripts/python.exe scripts/build_recording_viewer.py --config configs/recording_viewer_overlap_demo.json
& ./models/dsp-test-runtime/Scripts/python.exe scripts/evaluate_overlap_recovery.py --clip-seconds 5 --output data/overlap-evaluation-matched
```

The viewer's existing DSP/ASR dependencies and models must also be installed.
The example recording path is local to this workspace; replace it for another
machine. New uploads inherit `configs/recording_viewer.json` and run this same
path automatically. `--skip-recovery` builds a baseline-only comparison.

Unit tests use deterministic providers and need no model downloads, network,
API keys or databases. They cover both recovered speakers, track permutation,
exclusive references, malformed/silent/duplicated outputs, confidence failures,
missing references, unsupported speaker counts, provider failures, crop context,
boundary ownership, invalid configuration and preserving rejected baselines.

Final verification: **239 tests passed** with the available real DSP smoke tests
enabled. JavaScript syntax checks, Python compilation and HTTP checks passed.
The actual upload fixture `overlap-pipeline-smoke.wav` reached a completed page
through the local app. The served page returned HTTP 200, schema version 2 and
all three variants; audio range requests returned HTTP 206. Browser visual QA
could not be performed because the in-app browser rejected page observation
under its URL policy; no browser workaround was used.

The server at `http://127.0.0.1:5095/` serves the updated recording presentation.
The earlier presentation was backed up privately under
`data/listening-room/garyvee/pre-overlap-presentation`. Its audio was not changed.

## Real tests and what we may claim

On the 307.42-second GaryVee recording, the revised path initially promoted one
of 16 overlap cores: 51.591–52.259 seconds. Five were rejected and ten skipped.
The recognized texts there were “Better than that,” and “people.” on different
speaker rows. This is a machine result requiring listening review, not a human
reference transcript or a measured real-overlap accuracy improvement.

For a separate controlled test, three pairs of five-second exclusive clips from
this recording were mixed digitally. The known original waveforms permit true
scale-invariant SDR measurement. The mean **per-pair SI-SDR improvements** were:

| Estimated source pair | SI-SDR improvement over mixture |
| --- | ---: |
| SPEAKER_00 / SPEAKER_02 | +15.95 dB |
| SPEAKER_00 / SPEAKER_03 | -6.64 dB |
| SPEAKER_02 / SPEAKER_03 | +7.86 dB |

All three full recovery attempts failed the recognition-confidence gate despite
some strong signal improvements. This is useful evidence that separation quality
is not equivalent to complete, correctly attributed text. Selection relies on
estimated exclusive regions, not human speech/speaker annotation; music or an
incorrect diarizer label can contaminate a source. These three pairs are a small
development check, not a representative evaluation set. The first experimental
revision rejected the controlled pairs earlier at the speaker-matching gate;
bandwidth matching and the embedding change allowed them to reach ASR checks.

For the SI-SDR metric, remove DC, project estimate `y` onto reference `s` as
`target = (yᵀs / sᵀs)*s`, then compute
`10*log10(||target||² / ||y-target||²)`. Improvement subtracts the same metric
computed for the unseparated mixture. Output-to-source permutation is optimized
**only for benchmark scoring**, never used as oracle identity in production.

Do not report an overlap WER or speaker-attributed WER from these tests. Isolated
Whisper output is only a silver reference. A proper next evaluation needs human
transcripts per speaker, overlap-specific WER, speaker-attributed WER, recovery
coverage, false-promotion rate, and runtime on a held-out recording. Before
selecting a larger ASR or another separator, measure these on the same fixed set.

## Presentation script

1. Play the original at an overlap. Explain: “Detecting two voices is not the
   same as understanding both.”
2. Show **Nemotron · original transcript**. Point out uncertain or unresolved
   overlapping words.
3. Switch to **Nemotron + overlap recovery**, go to approximately 51.6 seconds,
   and show independently recovered rows with **Separated · review** labels.
4. Open **How to read this → Overlap recovery decisions**. Show a rejected
   window too: “The system exposes failure instead of guessing who said it.”
5. Explain the controlled test, including the negative result. Never call the
   +15.95 dB example a percentage transcription accuracy.
6. End with the remaining work: manually labelled evaluation, stronger ASR
   comparison, better meeting-domain separation, and eventual 3+ simultaneous
   speaker support. The current implementation is not that final claim.

## Primary references

- [NVIDIA Nemotron-3-Diarization model card](https://huggingface.co/nvidia/Nemotron-3-Diarization): activity prediction, not word recognition.
- [SpeechBrain SepFormer Libri2Mix model card](https://huggingface.co/speechbrain/sepformer-libri2mix): selected checkpoint, required 8 kHz input and out-of-domain caveat.
- [SpeechBrain separation interface](https://speechbrain.readthedocs.io/en/develop/API/speechbrain.inference.separation.html): source-separation inference contract.
- [Microsoft NOTSOFAR baseline](https://github.com/microsoft/NOTSOFAR1-Challenge): meeting separation and recognition as distinct stages.
