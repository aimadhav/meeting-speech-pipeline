# Uploading a new recording

Double-click `Start-Listening-Room.cmd` in the project folder. It starts the
loopback-only app and opens its page. Keep that local server window running.
Click **New recording**, choose the file, and click **Process recording**.
The page shows queued/processing/error state and opens the new transcript when
processing completes. No paid API, OAuth or remote audio upload is involved.

The saved `file://` HTML still works for reading the existing transcript. Its
New recording button explains that real processing needs the local app and
provides that app's link and startup command. It does not try cross-origin
uploads from a file page or claim that speech models run inside static HTML.

## Limits and isolation

`configs/recording_upload.json` controls supported extensions, a 128 MiB upload
limit, a 30-minute decoded-duration limit, socket/process timeouts, polling and
a maximum of four accepted pending/running jobs. Processing uses one worker to
avoid multiple models exhausting CPU/RAM. The current recognizer is English.

Each upload is stored under a generated UUID in
`data/listening-room/uploads/<id>/`. The original upload, private processing
configuration/log and completed `result/` are separate. Existing recordings are
never replaced. Playback keeps the uploaded extension rather than mislabelling
WAV/M4A/etc as MP3. The completed bundle includes both upload UI assets.

The HTTP app accepts binary content, not a client-supplied local source path.
It validates filename/extension/length, rejects path traversal and Windows
reserved device filenames, and never uses shell interpolation. Cross-origin
writes and non-loopback Host headers are rejected; no wildcard CORS is enabled.
The server continues to support byte-range playback and serves only allowlisted
presentation files, not private process logs/configuration.

If a file is over the configured duration, decoding is bounded and the job
fails explicitly rather than presenting a silently truncated transcript. Model
and process failures are visible in the UI without exposing raw private logs.

## Architecture

The job DTOs are in `recording_viewer/models/upload.py`. Upload storage and
processing are narrow protocols in `interfaces/uploads.py`. The bounded job
service depends on those protocols; filesystem storage, subprocess integration
and the explicit mock processor are adapters. The HTTP script is the composition
root and selects the real adapters. Inference runs through the same existing
DSP, timestamped recognizer and stacked-overlap viewer pipeline.

Job status is held in memory. Restarting the local server loses in-flight status
tracking; completed folders remain on disk. This is a local demo queue, not a
durable/distributed job system. Closing the dialog does not cancel an already
accepted job. The UI does not show fabricated progress percentages.

## Verification

Isolated tests cover valid uploads, same-name recording isolation, invalid
filenames/extensions/sizes, interrupted content, queue capacity, worker failure,
status/result routing, and cross-origin/Host rejection. Existing range-playback
tests remain in place. Rejected small request bodies are drained before closing
the socket to avoid Windows dropping the useful HTTP error response.

A real 16-second two-speaker WAV was uploaded through the HTTP API, processed
with the installed DSP and local base.en recognizer, and produced a new page
with 34 recognized words and an `audio.wav` playback asset. The original GaryVee
recording and its cached transcript were preserved.

Final full-suite verification passed 210 tests, including real-model integrations.
The browser file chooser → upload → queued/processing state → automatic result
navigation was also tested with the real two-speaker recording. The resulting
page showed the new filename, 16-second duration, two estimated speakers and 34
recognized words. Existing saved-page speech data was not replaced.

Run the app from a terminal with:

```powershell
python scripts/serve_recording_viewer.py
```

The default page/port come from external configuration. Optional `--directory`
and `--port` arguments remain available. The configured processing interpreter
must match the installed compiled model dependencies on this machine.
