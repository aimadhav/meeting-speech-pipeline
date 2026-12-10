"""Recognition filtering works offline without model weights or audit tools."""

from dataclasses import replace
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
import pytest

from recording_viewer.adapters.faster_whisper import FasterWhisperTranscriber
from recording_viewer.config import RecordingViewerConfig
from recording_viewer.exceptions import RecordingViewerError
from recording_viewer.services.recognition_quality import recognition_rejection_reasons


@pytest.mark.parametrize(
    "no_speech,log_probability,compression,expected",
    [
        (0.936, -0.243, 1.57, ()),
        (0.94, -2.0, 1.6, ("no_speech_probability", "segment_log_probability")),
        (0.94, -1.0, 1.6, ("no_speech_probability",)),
        (0.1, -2.0, 1.6, ("segment_log_probability",)),
        (0.94, -0.24, 3.0, ("compression_ratio",)),
        (0.6, -1.0, 2.4, ()),
    ],
)
def test_conditional_filter_preserves_confident_text_and_other_guards(
    no_speech: float,
    log_probability: float,
    compression: float,
    expected: tuple[str, ...],
) -> None:
    config = RecordingViewerConfig.load(Path("configs/recording_viewer.json"))
    assert config.no_speech_filter_mode == "conditional"
    assert recognition_rejection_reasons(no_speech, log_probability, compression, config) == expected


def test_quality_thresholds_remain_configurable() -> None:
    config = replace(
        RecordingViewerConfig.load(Path("configs/recording_viewer.json")),
        maximum_no_speech_probability=0.8,
        minimum_segment_log_probability=-0.5,
        maximum_compression_ratio=3.0,
    )
    assert recognition_rejection_reasons(0.7, -0.6, 2.5, config) == ("segment_log_probability",)
    assert recognition_rejection_reasons(0.9, -0.5, 3.1, config) == (
        "no_speech_probability", "compression_ratio",
    )


def test_invalid_filter_mode_is_rejected() -> None:
    config = RecordingViewerConfig.load(Path("configs/recording_viewer.json"))
    with pytest.raises(RecordingViewerError, match="Invalid no-speech filter mode"):
        replace(config, no_speech_filter_mode="disabled")


@pytest.mark.parametrize("vad", [True, False])
@pytest.mark.parametrize("mode", ["conditional", "legacy_strict"])
def test_transcriber_applies_filter_without_changing_vad_or_word_times(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, vad: bool, mode: str,
) -> None:
    (tmp_path / "model.bin").write_bytes(b"mock weights")
    config = replace(
        RecordingViewerConfig.load(Path("configs/recording_viewer.json")),
        model_directory=str(tmp_path), vad_filter=vad, no_speech_filter_mode=mode,
    )

    def segment(start: float, text: str, noise: float, logprob: float, compression: float) -> SimpleNamespace:
        return SimpleNamespace(
            start=start, end=start + 1, text=text, no_speech_prob=noise,
            avg_logprob=logprob, compression_ratio=compression,
            words=[SimpleNamespace(start=start, end=start + 1, word=text, probability=0.9)],
        )

    segments = [
        segment(0, " confident", 0.936, -0.243, 1.57),
        segment(1, " uncertain", 0.1, -2.0, 1.6),
        segment(2, " repeated", 0.1, -0.2, 3.0),
        segment(3, " retained", 0.1, -0.2, 1.6),
    ]

    class Model:
        def __init__(self, *args: object, **kwargs: object) -> None:
            pass

        def transcribe(self, samples: np.ndarray, **kwargs: object) -> tuple[list[SimpleNamespace], None]:
            assert kwargs["vad_filter"] is vad
            assert kwargs["word_timestamps"] is True
            return segments, None

    monkeypatch.setitem(sys.modules, "faster_whisper", SimpleNamespace(WhisperModel=Model))
    words = FasterWhisperTranscriber(config).transcribe_samples(np.ones(5 * 16000, dtype=np.float32), 16000)
    expected = [(0, 1, " confident"), (3, 4, " retained")] if mode == "conditional" else [(3, 4, " retained")]
    assert [(word.start, word.end, word.text) for word in words] == expected
