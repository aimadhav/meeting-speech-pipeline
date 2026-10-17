# Shared full-podcast demonstration

The project author explicitly requested publication of the 57-minute podcast and
its results. The one selected recording is exported to `demos/podcast-57min/`;
all other raw recordings, local paths, logs and review stores remain ignored.

The unchanged MP3 is accompanied by the full GitHub-readable transcript, all
three saved presentation variants, a read-only interactive viewer, aggregate
gain-fix results and three corrected one-second-context overlap comparisons.
Each comparison includes its exact original mixture and both separated WAVs.

The full-recording recovery is historical and predates the gain fix. It was not
rerun as part of publication. The default shared view uses the original Nemotron
timeline, and the later corrected clip experiments are clearly separated.
The demo does not claim validated speaker identities, word accuracy, perfect
source isolation or full-recording overlap recall.

`configs/podcast_demo_export.json` explicitly selects local artifact locations
and example IDs. `scripts/export_podcast_demo.py` checks the source hash and
frozen core intervals, copies only allowlisted fields/assets, strips private
state, escapes embedded JSON, and refuses to overwrite an existing export.
It never runs models or changes source audio or annotations. Text is written as
LF, and scoped Git attributes preserve manifest hashes across platforms.

The root `README.md` in the demo is directly readable on GitHub. Opening the
downloaded `index.html` needs no Python or model setup. GitHub's source viewer
does not itself execute HTML; a live interactive website requires separate
static hosting, which this publication does not configure.

Verification: 12 isolated export tests cover allowlisting, escaping, source
identity, manifest hashes, matching clip lengths, non-destructive output and
portable line endings. The full suite passed 342 tests with four opt-in model
benchmarks skipped. The original MP3 hash was independently verified before
staging. The automated browser disallowed `file://` navigation, so no successful
offline browser preview is claimed. Podcast rights remain with its owners;
the source-code license does not grant audio redistribution rights.
