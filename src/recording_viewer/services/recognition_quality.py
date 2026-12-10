"""Pure, reusable quality decisions for live decoding and captured-output replay."""

from recording_viewer.interfaces.recognition_quality import RecognitionQualityPolicy


def recognition_rejection_reasons(no_speech_probability: float, average_log_probability: float,
                                  compression_ratio: float, policy: RecognitionQualityPolicy) -> tuple[str, ...]:
    """Preserve confident text despite a high window-level no-speech prior.

    faster-whisper 1.2.1 keeps high-log-probability text even when no_speech_prob
    exceeds its threshold. Legacy mode exists only for reproducible comparisons.
    The application's separate low-log-probability and repetition checks remain.
    """
    high_no_speech = no_speech_probability > policy.maximum_no_speech_probability
    reject_no_speech = high_no_speech and (policy.no_speech_filter_mode == "legacy_strict"
        or average_log_probability <= policy.minimum_segment_log_probability)
    return tuple(name for name, rejected in (
        ("no_speech_probability", reject_no_speech),
        ("segment_log_probability", average_log_probability < policy.minimum_segment_log_probability),
        ("compression_ratio", compression_ratio > policy.maximum_compression_ratio)) if rejected)
