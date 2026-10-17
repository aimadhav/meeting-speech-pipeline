# Public, read-only podcast demonstration

Open the results directly, without a repository download, model installation, or sign-in:

**https://podcast-dsp-results-57min.madhavofficial23.chatgpt.site**

The **Results & overlap examples** link opens the experiment report and three
mixture-versus-separated-track listening comparisons.

## What viewers can inspect

- The complete 57:18.62 recording, using a separate compressed AAC playback copy.
- Searchable, timestamped speech with estimated speaker groups and stacked overlapping turns.
- Original Nemotron, Sherpa comparison, and historical overlap-recovery timelines.
- Full text export, results JSON, and short overlap examples including rejected output.

The host does not provide byte-range streaming for this audio asset. On the first
play or timestamp click, the player downloads the approximately 25 MB playback
copy once and creates a local browser audio URL. It then seeks across the whole
recording reliably. A visible loading message, timeout, and click-to-retry path
handle slow or failed downloads. There are no uploads or model inference on this
public page. Processing and review remain in the separate local application.

## Interpreting the results honestly

Five acoustic voice groups are not five verified identities. Words can be wrong,
overlap detection has false alarms, and separated tracks can still leak voices.
The whole-recording recovery snapshot predates the separator-gain correction;
publishing the page does **not** mean the whole recording was rerun after that fix.

The later, small gain experiment covered 12 manually reviewed detector-positive
clips: three true overlaps and nine negative controls. Shared-peak normalization
with one-second context passed quality gates on two of three true overlaps,
versus zero of three without it; false acceptance fell from two of nine to one
of nine controls. These are gate results, **not** measured transcription accuracy,
WER, missed-overlap rate, or a representative whole-recording benchmark.

The original MP3, saved recognition output, and private human-review stores are
not modified by website preparation. The public report contains sanitized saved
artifacts, not local paths, credentials, or raw review stores. Podcast rights
remain with their owners; the code license does not license the audio.

## Reproducible website preparation

`configs/podcast_site.json` controls export paths, playback encoding, size budget,
and loading timeout. From the repository root, with the project dependencies:

```powershell
python scripts/prepare_podcast_site.py
```

This requires the sanitized `demos/podcast-57min` snapshot and an already
registered Site checkout at `data/sites/podcast-results`, with its existing
`.openai/hosting.json` identity. It does not register another Site or run speech
models. The Site checkout, playback copy, and publication archive stay under
ignored `data/`; source publishing and deployment use the supported Sites workflow.

Automated preparation tests use synthetic files and a mock encoder. Browser-audio
adapter tests use a fake audio element and fake downloads, covering one-download
caching, retry, decode errors, and timeout. They need no external API keys.

## A short presentation walkthrough

1. Open the link and explain that speaker numbers are anonymous model estimates.
2. Search for `hospitality`; click a timestamp to compare audio against words.
3. Clear search and choose **Overlaps** to show simultaneous turns stacked.
4. Open **Results & overlap examples** and compare the original mixture with both tracks.
5. Show the rejected example and explain leakage, uncertainty, and why gate
   acceptance cannot substitute for human-verified word accuracy.
