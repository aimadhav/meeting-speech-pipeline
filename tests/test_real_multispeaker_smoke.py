"""Opt-in downloaded-model integration; ordinary tests never require these assets."""

from dataclasses import replace
import os
from pathlib import Path
import wave
import pytest

pytestmark = pytest.mark.skipif(os.environ.get("RUN_REAL_DSP") != "1", reason="Opt-in real model benchmark; no downloads in tests")


def test_real_audio_dsp_stt_ai_contract(tmp_path: Path) -> None:
    from ai_layer.common.config_loader import load_config
    from ai_layer.common.local_stt import LocalSTTConfig, LocalWhisperSTTProvider
    from ai_layer.pipeline_orchestrator import AILayerOrchestrator
    from dsp import DSPConfig, DSPPipeline
    result = DSPPipeline(DSPConfig(random_audio_provider="local_model")).process_audio_file(
        "data/benchmarks/1-two-speakers-en.wav", tmp_path, "real_smoke")
    assert {s.preliminary_speaker_id for s in result.payload.segments} == {"SPEAKER_00", "SPEAKER_01"}
    for segment in result.payload.segments:
        with wave.open(segment.clip_path) as clip:
            assert (clip.getframerate(), clip.getnchannels()) == (16000, 1)
            assert abs(clip.getnframes() / 16000 - (segment.end_time - segment.start_time)) < 2 / 16000
    config = load_config("configs/ai_layer_config.yaml")
    config = replace(config, providers=replace(config.providers, mode="mock"))
    completed = AILayerOrchestrator(config, stt_provider=LocalWhisperSTTProvider(LocalSTTConfig())).process_dsp_payload(result.payload)
    assert len(completed.verified_transcript.turns) >= 2
    assert all(t.speaker_name in {"SPEAKER_00", "SPEAKER_01"} for t in completed.verified_transcript.turns)
    assert all("Transcribed speech from" not in t.text for t in completed.verified_transcript.turns)
    assert sum(len(t.text.split()) for t in completed.verified_transcript.turns) > 10
