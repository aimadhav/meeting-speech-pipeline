# Meeting Speech Pipeline

### Multi-speaker transcription, diarization, and overlapping-speech recovery

A Python speech-processing system that turns meeting recordings into **speaker-attributed, timestamped conversations**. It combines NVIDIA Nemotron diarization, Faster-Whisper ASR, speech separation, voice embeddings, and an interactive listening room to make multi-speaker audio inspectable and useful for meeting intelligence.

**Built by [Madhav Joshi](https://github.com/aimadhav)** as the DSP and speech-processing subsystem of a collaborative meeting assistant.

[Explore the interactive demo](https://podcast-dsp-results-57min.madhavofficial23.chatgpt.site/) · [Read the saved transcript](demos/podcast-57min/TRANSCRIPT.md) · [Inspect overlap examples](demos/podcast-57min/README.md#corrected-one-second-context-examples) · [Browse the DSP code](src/dsp/)

---

## Engineering highlights

- **Audio-to-transcript pipeline:** media decoding, 16 kHz mono normalization, signal preprocessing, VAD, diarization, word timestamps, and speaker attribution.
- **Overlapping-speech recovery:** context-aware crops, SepFormer source separation, independent transcription of separated tracks, TitaNet voice embeddings, and speaker matching.
- **Quality-aware processing:** recognition-confidence checks, repetition checks, signal validation, cross-track similarity checks, and explicit recovery decisions.
- **Interactive review:** recording uploads, synchronized audio playback, searchable transcripts, speaker filters, stacked overlapping turns, and side-by-side mixture/separated-track comparisons.
- **Google Meet artifact ingestion:** uploaded recordings and JSON, VTT, or timestamped text transcripts, with native speaker and timestamp provenance.
- **Evaluation and GPU profiling:** WER, CER, DER, JER, cpWER, tcpWER, processing time, and sampled GPU memory, supported by repeatable experiments and regression tests.
- **Contract-based integration:** structured audio clips and transcript DTOs connect the DSP subsystem to the meeting assistant's AI analysis layer.

## Results at a glance

Evaluated on an **AMI Meeting Corpus IHM headset-mix subset**, with WhisperX large-v3 as the comparison pipeline. Both systems used the same pinned Whisper large-v3 recognition weights and FP16 inference on a Tesla T4 GPU.

### Transcription quality

| Measurement | Result |
| --- | ---: |
| Project WER before the filtering correction | 37.51% |
| Project WER after the filtering correction | **27.48%** |
| Relative reduction in project WER | **26.7%** |
| WhisperX comparison WER | 27.16% |
| Difference between corrected project WER and WhisperX | **0.32 percentage points** |

The improvement was validated by applying the production filtering rule to captured decoder outputs. This controlled replay isolates the effect of transcription postprocessing while preserving the decoded words and model evidence.

### GPU efficiency

| Measurement | Project pipeline | WhisperX pipeline |
| --- | --- | --- |
| ASR backend | Faster-Whisper large-v3 | Faster-Whisper large-v3 |
| Diarization backend | Nemotron-3 | pyannote community-1 |
| Word timestamps | Faster-Whisper word timestamps | Wav2Vec2 forced alignment |
| Processing-time comparison | **43.3% lower** | Reference |
| Speed ratio | **1.76×** | Reference |
| Peak sampled GPU memory | **4.46 GiB** | 8.72 GiB |
| GPU-memory reduction | **48.9%** | Reference |

Runtime and memory figures come from the recorded GPU benchmark, using warm-up followed by repeated measurements. The recognition-filter refinement is evaluated separately through decoder-output replay. Memory measurements cover sampled whole-device usage.

## Whole-pipeline flowchart

```mermaid
flowchart TD
    A["Uploaded recording<br/>WAV / MP3 / M4A / MP4 / FLAC / OGG / WebM"] --> B["Decode and normalize<br/>FFmpeg · 16 kHz mono PCM"]
    B --> C["Signal preprocessing"]

    C --> D["Speaker activity timeline<br/>Nemotron diarization"]
    C --> E["Speech recognition<br/>Faster-Whisper + word timestamps"]
    C -.-> V["VAD and speech diagnostics"]

    D --> F["Temporal alignment<br/>Map words to active speakers"]
    E --> F
    F --> G{"Overlapping speaker activity?"}

    G -- "Regular turns" --> O["Compose speaker-attributed transcript"]
    G -- "Recovery path" --> H["Plan overlap crops<br/>Preserve session time and context"]
    H --> I["SepFormer source separation"]
    I --> J["Transcribe each separated track"]
    I --> K["TitaNet voice embeddings<br/>Match tracks to speaker references"]
    J --> L["Quality checks<br/>Signal · confidence · duplication · identity"]
    K --> L
    L --> O

    M["Uploaded Google Meet transcript<br/>JSON / VTT / timestamped text"] --> N["Parse native speakers and timestamps"]
    N --> P["Native transcript turns<br/>STTTranscriptOutput"]
    N --> Q["Timeline and clip generation"]
    D --> Q
    Q --> R["Timestamped audio clips<br/>AudioClipPayload"]

    O --> S["Listening room and overlap lab<br/>Playback · search · review · comparisons"]
    O --> T["Transcript exports<br/>Speaker IDs · timestamps · overlap provenance"]
    V -.-> S
    R --> U["AI-layer handoff"]
    P --> U
    U --> W["Collaborative meeting assistant<br/>Analysis · summaries · action items · retrieval"]
```

The neural diarization path processes the canonical recording, with energy VAD available as speech diagnostics. Recognition VAD is an independently configurable ASR setting. Native Meet transcripts enter through a dedicated parsing and transcript-contract path.

## How the speech engineering works

### 1. Canonical audio and speech activity

Input adapters decode supported media into a common audio representation. Preprocessing normalizes the signal, and frame-based VAD measures speech activity. Typed configuration controls model selection, thresholds, sample rate, decoding, and processing policies.

### 2. Who spoke when

The diarization adapter produces speaker activity intervals across the recording. A timeline service validates and orders those intervals while preserving simultaneous speakers. The system supports Nemotron and Sherpa-ONNX backends through provider interfaces.

### 3. What each speaker said

Faster-Whisper produces recognised words with timestamps and confidence. Temporal alignment assigns each word to speaker activity using interval coverage, then groups words into readable turns. Speaker and overlap provenance travel with the exported results.

### 4. Recovering overlapping speech

The recovery service selects overlapping passages and adds acoustic context. SepFormer separates the mixture into voice tracks; each track receives its own ASR pass. TitaNet embeddings are compared with clean speaker references using cosine similarity and assignment margins.

Signal-energy checks, source reconstruction, cross-track correlation, recognition confidence, and transcript similarity determine which recovered tracks enter the final timeline. A shared-peak gain correction preserves relative track balance while improving separator-output amplitude for downstream processing.

### 5. Recognition quality and the filtering correction

The recognition-quality service combines the decoder's no-speech score, average log probability, and compression ratio. Confident decoded speech is retained when a high window-level no-speech score appears alongside strong text evidence. Independent confidence and repetition checks remain part of the decision.

This change restored useful decoded words and delivered the measured **26.7% relative WER improvement**. A configurable legacy policy and focused regression tests support reproducible before/after verification.

### 6. Inspection and AI handoff

The listening room synchronizes audio with speaker-labelled turns and displays simultaneous speakers in stacked rows. The overlap lab brings together original mixtures, separated tracks, transcription variants, speaker selections, and human references.

For integration, `AudioClipPayload` carries timestamped audio segments, speaker labels, confidence, overlap state, source provenance, and warnings. Native Meet entries convert to `STTTranscriptOutput`. The collaborative application's `AILayerOrchestrator` consumes these contracts for downstream meeting analysis.

## What I engineered

- Modular DSP ingestion, preprocessing, diarization, timeline validation, and timestamped clip export.
- The composition of pretrained ASR, diarization, separation, and speaker-embedding models into a coherent processing workflow.
- Word-to-speaker alignment, overlapping-speech recovery, speaker-reference matching, and acceptance checks.
- A local recording-upload experience, synchronized transcript viewer, and human review/comparison tools.
- Benchmarking, decoder diagnostics, model comparisons, GPU performance analysis, and the recognition-filter correction.
- Typed provider interfaces, deterministic mock adapters, validated configurations, and regression coverage.
- DSP mathematics, architecture explanations, and project-presentation documentation.

## Technology stack

| Area | Technologies |
| --- | --- |
| Language and signal processing | Python, NumPy, SciPy, FFmpeg |
| ASR | Faster-Whisper / CTranslate2; Whisper large-v3 for the GPU comparison |
| Diarization | NVIDIA Nemotron-3, native runtime adapters, Sherpa-ONNX |
| Separation and identity matching | SpeechBrain SepFormer, TitaNet embeddings, ONNX Runtime |
| Evaluation | WER, CER, DER, JER, cpWER, tcpWER; AMI subset and podcast experiments |
| GPU experimentation | Kaggle, NVIDIA Tesla T4, FP16 inference |
| Application and collaboration | HTML, CSS, JavaScript, local Python HTTP service, Git, pytest |

## Explore the project

- **[Interactive listening demo](https://podcast-dsp-results-57min.madhavofficial23.chatgpt.site/):** explore audio alongside speaker-labelled text and overlap comparisons.
- **[Saved transcript](demos/podcast-57min/TRANSCRIPT.md):** inspect the exported conversation directly on GitHub.
- **[Overlap examples](demos/podcast-57min/README.md):** browse original mixtures, separated sources, and model outputs.
- **[DSP mathematics and physics](Documentation/DSP/01_DSP_Mathematics_and_Physics.md):** understand the signal-processing foundations.
- **[Overlap recovery architecture](Documentation/DSP/13_Robust_Overlap_Recovery.md):** inspect the separation, matching, and validation workflow.
- **[Run guide](Documentation/DSP/17_Code_Review_And_Run_Guide.md):** configure the application and model runtimes.

## Run locally

Python **3.11+**. From a Windows PowerShell terminal:

```powershell
git clone https://github.com/aimadhav/meeting-speech-pipeline.git
cd meeting-speech-pipeline
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev,diarization]"
python -m pip install -r requirements-recording-viewer.txt
```

Prepare the configured diarization and recognition assets:

```powershell
python scripts/setup_diarization.py --native --with-stt
```

Point `python_executable` in `configs/recording_upload.json` to `.venv/Scripts/python.exe`. Model paths, runtime settings, and overlap-recovery configuration are managed in `configs/`. The [recovery guide](Documentation/DSP/13_Robust_Overlap_Recovery.md) covers the isolated separator runtime and its model assets.

Launch the application:

```powershell
python scripts/serve_recording_viewer.py --open-browser
```

Open **http://127.0.0.1:5095/**, choose **New recording**, and upload a supported file. The application queues the job and opens its speaker-attributed transcript for playback and review.

## Verification

The focused recognition-quality, transcript-viewer, and overlap-recovery suite passed **55 tests**. These tests exercise model adapters through deterministic fixtures, including confidence handling, timestamp preservation, word attribution, and recovery behavior.

```powershell
python -m pytest tests/test_recognition_quality.py tests/test_recording_viewer.py tests/test_overlap_recovery.py -q
```

## Repository structure

```text
src/
  dsp/                  Audio input, preprocessing, VAD, diarization, timelines, clips
  recording_viewer/     ASR, alignment, recovery, uploads, and transcript presentation
  overlap_lab/          Listening review, separation comparisons, and scoring
  audio_benchmarks/     Dataset evaluation and speech-quality metrics
  ai_layer/             Collaborative meeting-analysis services and shared contracts
configs/                Typed runtime and model policies
scripts/                Setup, processing, serving, and evaluation entry points
tests/                  Offline fixtures and regression suites
web/                    Listening-room and overlap-lab interfaces
demos/                  Published conversation and separation examples
Documentation/          DSP mathematics, architecture, experiments, and presentations
```

## Project context and attribution

This repository presents my DSP and speech-pipeline engineering within the [collaborative meeting-assistant project](https://github.com/PrithvirajSinghChauhan8444/Audio_File). The original Git history preserves the authorship and dates of all contributors.

The implementation integrates pretrained models from NVIDIA, OpenAI/SYSTRAN, SpeechBrain, and the open-source speech ecosystem. Evaluation uses the AMI Meeting Corpus and recorded conversations. Model, dataset, and media attribution remains with the respective creators and rights holders.
