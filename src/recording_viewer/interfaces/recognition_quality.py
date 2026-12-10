"""Read-only settings needed by the pure recognition quality decision."""

from typing import Protocol


class RecognitionQualityPolicy(Protocol):
    """Keep quality decisions independent of runtime configuration/storage classes."""

    @property
    def maximum_no_speech_probability(self) -> float: ...

    @property
    def minimum_segment_log_probability(self) -> float: ...

    @property
    def maximum_compression_ratio(self) -> float: ...

    @property
    def no_speech_filter_mode(self) -> str: ...
