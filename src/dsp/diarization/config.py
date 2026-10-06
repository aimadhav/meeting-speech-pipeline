"""Validated configuration for optional CPU multi-speaker inference."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import math

from dsp.exceptions import DiarizationConfigurationError


@dataclass(frozen=True)
class LocalDiarizationConfig:
    segmentation_model: str = "models/diarization/sherpa-onnx-pyannote-segmentation-3-0/model.onnx"
    embedding_model: str = "models/diarization/nemo_en_titanet_small.onnx"
    num_speakers: int = -1
    cluster_threshold: float = 0.9
    num_threads: int = 2
    window_shift_ratio: float = 0.1
    min_duration_on: float = 0.2
    min_duration_off: float = 0.3

    def __post_init__(self) -> None:
        if not isinstance(self.num_speakers, int) or isinstance(self.num_speakers, bool):
            raise DiarizationConfigurationError("num_speakers must be an integer")
        if not isinstance(self.num_threads, int) or isinstance(self.num_threads, bool):
            raise DiarizationConfigurationError("num_threads must be an integer")
        if self.num_speakers != -1 and self.num_speakers < 1:
            raise DiarizationConfigurationError("num_speakers must be -1 (automatic) or a positive count")
        if not math.isfinite(self.cluster_threshold) or not 0 < self.cluster_threshold < 2:
            raise DiarizationConfigurationError("cluster_threshold must lie between 0 and 2")
        if self.num_threads < 1 or not 0 < self.window_shift_ratio <= 1:
            raise DiarizationConfigurationError("Invalid thread count or segmentation window shift")
        if any(not math.isfinite(v) or v < 0 for v in (self.min_duration_on, self.min_duration_off)):
            raise DiarizationConfigurationError("Segment durations must be finite and non-negative")

    @classmethod
    def from_mapping(cls, values: dict[str, Any]) -> "LocalDiarizationConfig":
        """Load the local_model section without accepting unknown parameters."""
        try:
            return cls(**values)
        except (TypeError, ValueError) as error:
            raise DiarizationConfigurationError(f"Invalid local_model configuration: {error}") from error

    def validate_assets(self) -> None:
        """Model files are explicit local inputs; inference never downloads them."""
        for filename in (self.segmentation_model, self.embedding_model):
            if not Path(filename).is_file():
                raise DiarizationConfigurationError(
                    f"Missing diarization model: {filename}. Run python scripts/setup_diarization.py first."
                )
