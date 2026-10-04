"""Stable data contracts shared by DSP stages and downstream consumers."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class AudioMetadata:
    """Describes an audio buffer in the canonical DSP representation."""

    source_path: Path
    sample_rate: int
    channels: int
    sample_width: int
    frame_count: int

    @property
    def duration_seconds(self) -> float:
        """Return the duration represented by the metadata."""

        return self.frame_count / self.sample_rate


@dataclass(frozen=True)
class AudioBuffer:
    """Audio samples plus metadata.

    Samples are shaped ``(frames, channels)`` and use float32 values in the
    range approximately ``[-1, 1]``.
    """

    samples: np.ndarray
    metadata: AudioMetadata

    def __post_init__(self) -> None:
        if self.samples.ndim != 2:
            raise ValueError("Audio samples must have shape (frames, channels)")
        if self.samples.shape[0] != self.metadata.frame_count:
            raise ValueError("Metadata frame count does not match the samples")
        if self.samples.shape[1] != self.metadata.channels:
            raise ValueError("Metadata channel count does not match the samples")

    @property
    def duration_seconds(self) -> float:
        """Return the audio duration in seconds."""

        return self.metadata.duration_seconds


@dataclass(frozen=True)
class VoiceActivitySegment:
    """A contiguous interval classified as active speech."""

    start_time: float
    end_time: float
    confidence: float

    def __post_init__(self) -> None:
        if self.start_time < 0 or self.end_time <= self.start_time:
            raise ValueError("Voice activity intervals must have positive duration")
        if not 0 <= self.confidence <= 1:
            raise ValueError("Voice activity confidence must be in the range [0, 1]")
