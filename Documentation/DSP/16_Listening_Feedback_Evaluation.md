# From listening feedback to a measured overlap experiment

Date: 18 October 2026. All processing described here ran locally on the uploaded
57-minute podcast. Nothing was sent to a cloud API. Existing recordings,
transcripts, word references and human listening labels were not rewritten.

## What the user reviewed

The source-bound listening store is at revision 14. Its 12 starter examples contain:

- Eight passages with one audible voice.
- One passage with two voices taking turns, not talking simultaneously.
- Three passages with simultaneous speech: 21:23.47, 39:32.88 and 54:54.49.

These are activity labels, not verified transcripts. They do not establish the
correct words on either separated track. They are also not training data: the
models received audio and the pre-existing model timeline, not these verdicts.
The verdicts were joined to results afterwards for evaluation.

The experiment froze the source hash, exact intervals, review revision and
canonical label hash before comparison. The nine non-overlap examples became
negative controls; we did not silently discard them to make recovery look better.

## A real amplitude bug

The local SpeechBrain separator is called through `separate_batch`. Inspection of
the installed implementation showed that this returns decoded floating-point
tracks without the peak normalization performed by its `separate_file` helper.

For the 21:23 clip, the mixture had a peak near 0.98, but raw separated tracks had
peaks around 35.5. Those tracks were passed directly into Whisper and speaker
embeddings. WAV playback received separate attenuation, so listening to a WAV did
not reveal that the inference input had an inappropriate absolute scale.

Floating-point arrays can represent these large values without clipping. That
does not mean an audio model expecting normalized PCM should receive them.

### The correction

For separated samples \(s_i[n]\), first measure the joint peak:

\[
P = \max_{i,n}|s_i[n]|.
\]

With configured peak limit \(L=0.98\), use **one common attenuation**:

\[
g = \begin{cases}1, & P=0,\\ \min(1,L/P), & P>0,\end{cases}
\qquad y_i[n] = g s_i[n].
\]

The same positive gain is applied to both tracks. Their relative level, polarity,
timing and energy ratio are preserved. Quiet tracks and silence are never
amplified. For example, a peak of 35.5 implies a gain of about 0.0276.

This is not source separation, overlap detection, denoising or proof of speaker
identity. It fixes the scale of the separator output before downstream consumers.
It is not an independently fitted gain per speaker and does not use human labels.

Boundary checks reject empty, non-finite, non-mono or unequal-length tracks. The
adapter returns the original peak and applied gain as diagnostic metadata.

## Real A/B results

The model weights, one-second requested context and quality thresholds were kept
the same. The controlled change was raw versus shared-peak separator output.

| Measurement on reviewed passages | Raw output | Shared-peak output |
| --- | ---: | ---: |
| Confirmed overlaps passing recovery gates | 0/3 | 2/3 |
| Negative controls incorrectly passing recovery gates | 2/9 | 1/9 |

The remaining false acceptance is the turn-taking passage around 12:01.52.
Two recoverable streams in a contextual clip do not prove simultaneous speech in
its core. This remains a real limitation, not a successful overlap recovery.

The confirmed passages behaved as follows:

| Time | Raw gate result | Gain-corrected gate result |
| --- | --- | --- |
| 21:23.47 | Ambiguous speaker match | Passed |
| 39:32.88 | Ambiguous speaker match | Rejected: low recognition confidence |
| 54:54.49 | No secondary words recovered | Passed |

Machine track examples after correction include “totally cool with” and “Oh
yeah. It is the fucking…” at 21:23, and “Yeah,” / “aspire to be” at 54:54.
These are inspectable hypotheses, **not certified quotations or word ground truth**.
The existing speaker IDs remain anonymous estimates, not identified people.

Three-second requested-context runs were also tried on the three positives. They
still passed 2/3; the 39:32 passage remained below recognition confidence. No
negative controls were run at three seconds, so that context was not promoted.
Context can be shortened automatically to exclude an unrelated third speaker.

The complete local experiment includes 12 raw comparisons, 12 corrected
one-second comparisons, and three corrected positive-only context diagnostics.

## Detection experiments that were not promoted

### Short-context native recheck

A fixed native diarization preset rechecked each passage with ten seconds of
surrounding audio, full attention, onset 0.65, offset 0.55 and no activity padding.
The local model ran successfully on all 12 clips. It retained all three confirmed
overlaps, **but also retained all nine false alarms**. It did not solve the false
overlap problem and was not applied to production.

Each clip's native speaker indices are local to that inference. They must not be
interpreted as matching the full-recording speaker IDs. Only concurrent distinct
activity was evaluated, not identity accuracy.

The first batch finished inference but exposed a post-processing DTO field-name
bug. Its files were preserved. The repaired runner reran the complete batch in a
fresh `native-recheck-r2` folder, with model, command and code fingerprints, rather
than silently attaching a new manifest to old outputs.

### Duration-only prioritization

A deterministic, class-stratified split used eight calibration and four held-out
examples. The selection rule first avoided missing calibration positives, then
minimized false alarms, then preferred the smallest tied threshold.

The selected 1.2-second duration rule retained the one held-out true overlap and
reduced false alarms there from 3 to 1. Across all 12 reviewed cases it retained
3 positives and reduced false alarms from 9 to 2.

This was **not enabled**. It is a compute/prioritization experiment, not an
acoustic detector. Short genuine interruptions elsewhere could be removed.
The labels were already visible to the human and agent, so even the split is not
a blinded independent benchmark.

## What changed for future processing

`configs/overlap_recovery.json` explicitly enables `separator_gain_mode:
"shared_peak"` with `separator_peak_limit: 0.98`. New Lab jobs and newly executed
recovery runs receive bounded separator output before ASR and embeddings.

The public recovery DTO gained backward-compatible optional gain diagnostics.
Old configuration files without the new fields still load with legacy `raw`
behavior, enabling reproducible explicit A/B comparisons. New result files record
the gain mode and peaks, and the Lab variant label identifies shared-peak runs.

No confidence threshold was lowered. The default one-second context, minimum
overlap duration, identity gates and recovery budget were not changed. The
57-minute production transcript and older comparison results were not rebuilt or
relabeled as corrected output. Build-cache signatures include policy and recovery
code so a future requested rebuild does not reuse the old recovery cache.

The Lab history merge was also corrected: completed jobs cached in a long-running
server no longer displace newer persisted experiments. Queued/running jobs remain
first. After restarting the idle local server, its API returned all 15 corrected
comparisons in recent history and still reported review revision 14 with 12 labels.

## Verification

The final offline suite passed **323 tests**, with four opt-in real-model benchmark
tests skipped by design. The separately executed real model experiments above
are not simulated by that test count. New tests cover gain preservation and input
validation, mock separator integration, configuration compatibility, deterministic
evaluation splits, holdout isolation, DTO conversion and history ordering.

The raw SHA-256 hashes of both the original listening-label file and the separate
word-reference file were checked before and after the work and remained identical.
No commits or pushes were made during this experiment.

## Architecture and repeatability

```text
ListeningReview DTOs (frozen snapshot; read-only)
    -> pure evaluation functions -> descriptive counts / calibration ablation

Existing audio + model timeline
    -> separator adapter -> shared gain -> ASR + voice matching -> quality gates
    -> new private Lab result files
    -> join human activity verdicts for comparison, after inference
```

The gain function is pure and independent of Torch, SpeechBrain, FFmpeg and cloud
services. The adapter depends on canonical recovery DTOs. Mock subprocess tests
verify that the actual adapter applies gain before returning samples, while the
existing mock recovery providers exercise downstream behavior without models.

Policies live in `configs/listening_feedback_evaluation.json`,
`configs/listening_native_recheck.json` and the explicit calibrated recovery
policy. The scripts are composition roots, not imports into domain services:

1. `scripts/evaluate_listening_feedback.py --prepare-only` freezes labels and
   refuses to overwrite a different snapshot under the same revision.
2. `scripts/run_feedback_gain_trials.py` runs gain trials with fingerprints and
   resumable completed results. Text references remain blank and unreviewed.
3. `scripts/recheck_listening_overlaps.py` runs the fixed native diagnostic in a
   fresh named experiment directory; unmanifested output cannot be silently reused.
4. `scripts/evaluate_listening_feedback.py --native-recheck-report <result.json>`
   collects compatible completed runs and creates the local report.

An exact command and all run IDs are retained in the private artifacts under:

```text
data/overlap-lab/feedback-evaluation/
  287c1cf699f7f739a961c8907bc06058/revision_14/
    snapshot.json
    duration-evaluation.json
    separation-runs.json
    recovery-summary.json
    native-recheck-r2/result.json
    REPORT.md
```

Open the existing Overlap Lab and use **Inspect results → Comparison history** to
listen to the saved mixture and individual tracks. The recent-history limit can
hide older entries from that list; their underlying result files are preserved.

## What can and cannot be claimed in the demo

Say: “We used a small human-reviewed debugging set to expose a real amplitude
bug. After fixing it, two of three confirmed overlaps passed our automatic
recovery checks, while false acceptances decreased. Rejected results remain
uncertain rather than being presented as recovered speech.”

Do not say “67% transcription accuracy”, “all overlap is solved”, or “the model
is trained on our corrections”. No word-error rate was measured: these labels
contain activity, not verified words. All reviewed passages were detector-positive,
so recording-wide missed-overlap rate and recall remain unknown.

The next useful validation is a small independent set containing clear single
speech, turn-taking and real overlap, including passages the detector did not
flag. Word references are only needed for a few confirmed overlaps when measuring
speaker-attributed word accuracy. A complete 57-minute manual transcription is
not needed for this debugging stage.
