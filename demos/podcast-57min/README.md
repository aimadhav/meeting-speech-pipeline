# 57-minute podcast: audio and DSP results

**57 Minutes of Business Tactics & Lessons l Podcast With Friends Ep. 15.mp3** · 57:18.62 · 11,552 raw recognizer word tokens.

## Open the results

- [Download/play the complete MP3](audio.mp3?raw=1).
- [Read the full speaker-labelled transcript directly in GitHub](TRANSCRIPT.md).
- [Inspect the machine-readable results](results.json) or [complete presentation data](transcript.json).
- Interactive player: download/clone this repository and open **`demos/podcast-57min/index.html`** in a browser. No Python, API key or speech-model installation is needed to view these saved results.
- Open **`examples.html`** beside it for the three corrected overlap comparisons, with original mixture and both separated tracks.

GitHub displays Markdown reports directly but does not execute this HTML viewer in its source-code view. A hosted interactive URL requires separate static hosting such as GitHub Pages; no hosting deployment is claimed here.

## Full-recording snapshot

This is the already processed full recording, not a new post-fix run. The interactive page starts with the original Nemotron timeline. The older recovery variant and Sherpa comparison remain selectable and explicitly unverified.

| Saved variant | Transcript rows | Estimated voice groups |
| --- | ---: | ---: |
| sherpa | 776 | 69 |
| nemo_native | 626 | 5 |
| overlap_recovery | 630 | 5 |

Older full-recording recovery audit: **2 accepted, 38 rejected, 430 skipped, 0 failed**. Its budget was limited; this does not mean all overlap was separated. Accepted is a gate decision, not human-verified correctness.

## Later gain-fix experiment — separate from the full recording

Twelve reviewed detector-positive passages contained three true overlaps and nine negative controls. The three-second context diagnostic tested positives only.

| Separator gain | Context | Confirmed overlaps passing gates | Negative controls incorrectly passing |
| --- | ---: | ---: | ---: |
| raw | 1 s | 0/3 | 2/9 |
| shared_peak | 1.0 s | 2/3 | 1/9 |
| shared_peak | 3.0 s | 2/3 | not tested |

## Corrected one-second-context examples

These are saved model hypotheses. Compare each mixture with both tracks. Players include context; displayed text owns only the stated core interval. No word-error accuracy is available without checked word references.

### 21:23.47–21:24.91: accepted

Reason: `quality_gates_passed_not_human_verified`. Playback covers 21:22.47–21:24.91.

[Original mixture](examples/overlap_0171/mixture.wav?raw=1) · [Separated track 1](examples/overlap_0171/track-1.wav?raw=1) · [Separated track 2](examples/overlap_0171/track-2.wav?raw=1)

- Track 1 (SPEAKER_02): "totally cool with"
- Track 2 (SPEAKER_00): "Oh yeah. It is the fucking..."

### 39:32.88–39:35.20: rejected

Reason: `low_recognition_confidence`. Playback covers 39:31.88–39:36.20.

[Original mixture](examples/overlap_0285/mixture.wav?raw=1) · [Separated track 1](examples/overlap_0285/track-1.wav?raw=1) · [Separated track 2](examples/overlap_0285/track-2.wav?raw=1)

- Track 1 (unassigned): "really look it. You know what I'm saying?"
- Track 2 (unassigned): "no, no, I know it's"

### 54:54.49–54:55.95: accepted

Reason: `quality_gates_passed_not_human_verified`. Playback covers 54:53.49–54:56.95.

[Original mixture](examples/overlap_0446/mixture.wav?raw=1) · [Separated track 1](examples/overlap_0446/track-1.wav?raw=1) · [Separated track 2](examples/overlap_0446/track-2.wav?raw=1)

- Track 1 (SPEAKER_03): "Yeah,"
- Track 2 (SPEAKER_00): "aspire to be"

## Limitations and attribution

- Speakers are anonymous acoustic groups, not verified people. Counts may be fragmented or wrong; Sherpa's large count here is not a claim that the podcast has that many people.
- Overlap detection has false positives; separation can leak another voice. A gate pass does not guarantee isolation or correct wording.
- This small non-blinded, detector-positive sample does not establish full-recording accuracy or recall. The full 57-minute transcript was not manually verified.
- This is a frozen, read-only demonstration. It cannot upload/process another recording or save reviews, and it does not contact a localhost backend.
- Audio was supplied for this project. Ownership remains with the podcast's rights holders; the repository's source-code license does not grant rights to the podcast audio.

Original MP3 SHA-256: `287c1cf699f7f739a961c8907bc060586161a224e6c956cee363f344090bf067`. The shared file is unchanged. `artifact-manifest.json` records hashes of all exported files. Private processing configurations, logs, local paths, caches and raw annotation stores are excluded.
