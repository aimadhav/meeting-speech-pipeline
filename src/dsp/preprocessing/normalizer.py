"""Canonical audio conditioning for the DSP front end."""

from dataclasses import replace

import numpy as np

from dsp.contracts import AudioBuffer, AudioMetadata


def to_mono(audio: AudioBuffer) -> AudioBuffer:
    """Average channels into one channel while preserving the duration."""

    if audio.metadata.channels == 1:
        return audio
    samples = audio.samples.mean(axis=1, keepdims=True).astype(np.float32)
    metadata = replace(audio.metadata, channels=1)
    return AudioBuffer(samples=samples, metadata=metadata)


def normalize_peak(audio: AudioBuffer, target_peak: float = 0.95) -> AudioBuffer:
    """Remove DC offset and scale the signal to a safe peak level."""

    if not 0 < target_peak <= 1:
        raise ValueError("target_peak must be in the range (0, 1]")
    samples = audio.samples.astype(np.float32, copy=True)
    samples -= samples.mean(axis=0, keepdims=True)
    peak = float(np.max(np.abs(samples), initial=0.0))
    if peak > 0:
        samples *= target_peak / peak
    return AudioBuffer(samples=samples, metadata=audio.metadata)


def resample_linear(audio: AudioBuffer, target_sample_rate: int) -> AudioBuffer:
    """Resample using linear interpolation for the dependency-light baseline."""

    if target_sample_rate <= 0:
        raise ValueError("target_sample_rate must be positive")
    source_rate = audio.metadata.sample_rate
    if source_rate == target_sample_rate:
        return audio
    source_count = audio.samples.shape[0]
    target_count = max(1, round(source_count * target_sample_rate / source_rate))
    source_positions = np.arange(source_count, dtype=np.float64)
    target_positions = np.linspace(0, source_count - 1, target_count)
    channels = [
        np.interp(target_positions, source_positions, audio.samples[:, channel])
        for channel in range(audio.metadata.channels)
    ]
    samples = np.stack(channels, axis=1).astype(np.float32)
    metadata = AudioMetadata(
        source_path=audio.metadata.source_path,
        sample_rate=target_sample_rate,
        channels=audio.metadata.channels,
        sample_width=audio.metadata.sample_width,
        frame_count=target_count,
    )
    return AudioBuffer(samples=samples, metadata=metadata)
