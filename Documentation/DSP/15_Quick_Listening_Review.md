# Quick listening review: mark voices without transcribing

## Open

Use **Quick listening** in the existing Overlap Lab header, or open:

`http://127.0.0.1:5095/lab/listen/?recording=<recording-id>`

For the full 57-minute podcast:

<http://127.0.0.1:5095/lab/listen/?recording=287c1cf699f7f739a961c8907bc06058>

This is an extension of the private loopback application. No Site is registered,
no model runs are started, no audio is uploaded, and no cloud service is needed.

## The user task

1. Press **Play interval only**, or **Play this interval** beside the answer
   choices. This starts from the interval's beginning every
   time and stops at its end. Optional context playback is a separate button;
   answer only about the central interval, not the context.
2. Choose one listening label:
   - Only the first candidate speaker.
   - Only the second candidate speaker.
   - One voice, identity unsure.
   - Both speaking together.
   - Both present but taking turns.
   - No speech.
   - Another voice / more people than the proposed pair.
   - Not sure.
3. Press **Save & next**. Skip and previous controls are also available. Selecting
   an answer alone does not save it; unsaved choices trigger a leaving warning.

No words, transcription, or WER review checkbox is required. Speaker IDs are
estimates, not names. Expand the voice guide to hear model-exclusive examples
when available. Those examples are not verified identity ground truth; the
identity-unsure answer remains valid.

The default queue contains at most 12 detected candidates distributed through
the recording. The policy prefers candidates at least 0.6 seconds long where
enough are available. The sample is a small debugging set, not a statistically
representative benchmark. **All candidates** remains available when needed.

Reload reconnects to saved labels and starts at the first unlabelled starter
passage. **Reload saved labels** refreshes stored revisions while preserving a
pending choice, allowing an explicit retry after another tab saves. JSON export
includes the source identity, label snapshots, and starter IDs. Existing text
reviews, model output and historical comparison scores are never rewritten.

## Separate contracts

`ListeningReview` in `src/overlap_lab/models/listening.py` contains:

```text
clip: ClipSpec                    # immutable detector-candidate ID and interval
verdict: one_speaker | two_overlapping | two_sequential |
         no_speech | other_voices | unsure
heard_speakers: tuple[str, ...]
```

The two speaker IDs on `ClipSpec` describe the **detector's proposed pair**, not
the human answer. The human answer is allowed to contradict the detector:

- `one_speaker` accepts one candidate ID, or no ID when identity is unsure.
- Both two-voice verdicts require the two candidate IDs.
- `no_speech`, `other_voices`, and `unsure` do not guess IDs.
- Duplicate IDs, unsupported labels and contradictory combinations are rejected.

Listening labels do not imply a reviewed transcript. `ReferenceAnnotation`,
`ExperimentRequest` and the WER scoring contract are unchanged. We deliberately
do not interpret old text such as "nothing" as a new listening label or silently
erase it. The user can preserve and separately correct those text references.

## Architecture and storage

```text
web/overlap-lab/listen/{index.html,listen.css,listen.js}
  -> /api/lab/listening and /api/lab/listening-reviews
  -> ListeningReviewService
       -> StudyRepository (read-only audio/timeline presentation contract)
       -> ListeningReviewRepository
            -> FileListeningReviewRepository (production)
            -> MockListeningReviewRepository (isolated tests)
```

The service imports DTOs and provider protocols, not DSP implementations or
model runtimes. The existing server is the composition root. The two pure
helpers select time-stratified clips and find exclusive model-timeline voice
examples; neither performs recognition or claims real identity verification.

Production labels are stored separately under ignored
`data/overlap-lab/listening-reviews/{recording-id}-{source-sha256}.json`.
Atomic replacement and revision compare-and-swap protect against stale tabs.
The source hash separates different recordings, and each label preserves the
exact candidate interval. An old label is not displayed for changed bounds.
Transcript-reference files under `data/overlap-lab/references/` are untouched.

Runtime values are external in `configs/overlap_lab.json`:

- `listening_sample_size`: 12.
- `listening_minimum_seconds`: 0.6.
- `listening_voice_seconds`: 3.
- Existing clip length, context, annotation and HTTP limits still apply.

| Request | Result |
| --- | --- |
| GET `/api/lab/listening?recording=<id>` | Recording choices, slim study, candidate intervals, starter IDs, saved labels, estimated voice examples |
| POST `/api/lab/listening-reviews` | Save `{recording_id, source_hash, revision, review}` and return the updated label document |

The same Host/Origin, request size, opaque recording-ID and file allowlist
boundaries apply. Unknown or changed candidates cannot be submitted as though
they were a reviewed detector interval. Revision/source conflicts return 409;
invalid labels return 400. No arbitrary files, model paths, execution requests,
or private worker logs are exposed.

## What can be concluded

The summary shows counts of human-labelled simultaneous speech, non-overlap,
and unresolved/other cases. It does **not** show WER or an overall accuracy score.
One voice, sequential turn-taking and no speech can reveal false overlap
positives. Other voices and uncertainty should be investigated separately.

Reviewing only predicted overlaps cannot measure overlap recall: we have not
checked non-candidate regions for missed overlaps. A convenient 12-case sample
also cannot establish whole-recording precision. Keep some independently
labelled examples out of tuning before comparing future algorithm changes.

## Verification

- Full offline suite: **275 passed, 4 opt-in tests skipped**.
- DTO success/failure cases, source/revision conflicts, persistence reload,
  unchanged text references, time-stratified sampling, exclusive voice examples,
  HTTP routes and malformed/cross-origin requests are tested without models.
- Both JavaScript files pass Node syntax checks.
- Real browser QA used a separate temporary synthetic-audio server: choose
  **No speech**, save/advance, reload, and confirm the label persisted.
- Interval-only synthetic playback stopped at 5.006637 seconds for an interval
  ending at 5 seconds (approximately 7 ms overshoot in that check). This is a
  browser observation, not a hard real-time guarantee. A frame-based stop and
  a time-update fallback keep the visible interval distinct from optional context.
- The real recording's page returns 12 starter candidates from 431 available
  candidates, with zero listening annotations prefilled. Its three existing text
  annotations retained the same file hash through implementation and restart.

Run the dedicated temporary browser-QA fixture, if desired:

```powershell
$env:PYTHONPATH = "$PWD/.test-deps"
& './models/dsp-test-runtime/Scripts/python.exe' tests/test_listening_reviews.py --port 5096
```

This uses synthetic tone audio, mock providers and temporary storage; it must not
be presented as a real diarization result or real-podcast human review.
