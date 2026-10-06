"""Reproducible real-audio benchmark; no fabricated accuracy without reference labels."""

import argparse
from dataclasses import asdict, replace
import json
from pathlib import Path
import sys
from time import perf_counter
import wave

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
if (ROOT / ".runtime-deps").is_dir():
    sys.path.insert(0, str(ROOT / ".runtime-deps"))

import yaml
from dsp.pipeline import DSPConfig, DSPPipeline
from dsp.evaluation import TimedSpeaker, diarization_error, read_rttm


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", type=Path)
    parser.add_argument("--reference", type=Path)
    parser.add_argument("--provider", choices=["local_model", "single_speaker"], default="local_model")
    parser.add_argument("--threshold", type=float)
    parser.add_argument("--speakers", type=int, default=-1)
    parser.add_argument("--output", type=Path, default=Path("data/benchmark_results"))
    args = parser.parse_args()
    values = yaml.safe_load((ROOT / "configs/ai_layer_config.yaml").read_text(encoding="utf-8"))["dsp"]
    config = DSPConfig.from_mapping(values)
    local = replace(config.local_model, num_speakers=args.speakers,
                    cluster_threshold=args.threshold if args.threshold is not None else config.local_model.cluster_threshold)
    config = replace(config, random_audio_provider=args.provider, local_model=local)
    session = f"{args.audio.stem}_{args.provider}_{local.cluster_threshold}"
    started = perf_counter()
    result = DSPPipeline(config).process_audio_file(args.audio, args.output, session_id=session)
    elapsed = perf_counter() - started
    segments = result.payload.segments
    folder = args.output / session
    errors = []
    for segment in segments:
        with wave.open(segment.clip_path, "rb") as clip:
            actual = clip.getnframes() / clip.getframerate()
            if clip.getframerate() != 16000 or clip.getnchannels() != 1 or abs(actual - (segment.end_time - segment.start_time)) > 2 / 16000:
                errors.append(segment.segment_id)
    report = {
        "input": str(args.audio), "provider": args.provider, "local_config": asdict(local),
        "duration_seconds": result.payload.duration_seconds, "elapsed_seconds": elapsed,
        "real_time_factor": elapsed / result.payload.duration_seconds,
        "speakers": sorted({s.preliminary_speaker_id for s in segments}),
        "segments": [asdict(s) for s in segments], "clip_validation_errors": errors,
        "warnings": result.warnings,
    }
    if args.reference:
        reference = read_rttm(args.reference)
        prediction = [TimedSpeaker(s.start_time, s.end_time, s.preliminary_speaker_id) for s in segments]
        report["evaluation"] = {str(collar): diarization_error(reference, prediction, collar) for collar in [0.0, 0.25]}
    (folder / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (folder / "prediction.rttm").write_text("\n".join(
        f"SPEAKER {args.audio.stem} 1 {s.start_time:.3f} {s.end_time-s.start_time:.3f} <NA> <NA> {s.preliminary_speaker_id} <NA> <NA>"
        for s in segments), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k not in {"segments", "local_config", "warnings"}}, indent=2))


if __name__ == "__main__":
    main()
