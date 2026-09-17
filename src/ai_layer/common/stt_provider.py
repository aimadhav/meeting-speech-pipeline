from typing import Protocol

from ai_layer.models.transcription_models import AudioClip


class STTProvider(Protocol):
    def transcribe_clip(self, clip: AudioClip) -> str:
        ...

    def transcribe_file_segments(self, audio_path: str) -> list[dict]:
        ...


class MockSTTProvider:
    """Deterministic STT mock keyed by clip metadata."""

    _DEFAULT_TRANSCRIPTS: dict[str, str] = {
        "clip_1": "Hello everyone, thanks for joining.",
        "clip_2": "Hi, I'm Sarah from the product team.",
        "clip_3": "The client renewed the annual contract on Monday.",
        "clip_4": "We decided to reschedule the launch date to October 15.",
        "clip_5": "David will prepare the slide deck by Friday.",
    }

    def transcribe_clip(self, clip: AudioClip) -> str:
        if clip.clip_id in self._DEFAULT_TRANSCRIPTS:
            return self._DEFAULT_TRANSCRIPTS[clip.clip_id]

        speaker = clip.preliminary_speaker_id.replace("_", " ")
        return f"Transcribed speech from {speaker}."

    def transcribe_file_segments(self, audio_path: str) -> list[dict]:
        return [
            {"start": 0.0, "end": 3.0, "text": "Hello everyone, thanks for joining.", "speaker_id": "Speaker_1"},
            {"start": 3.5, "end": 7.0, "text": "Hi, I'm Sarah from the product team.", "speaker_id": "Speaker_2"},
            {"start": 7.5, "end": 11.0, "text": "The client renewed the annual contract on Monday.", "speaker_id": "Speaker_2"},
            {"start": 11.5, "end": 15.0, "text": "We decided to reschedule the launch date to October 15.", "speaker_id": "Speaker_1"},
            {"start": 15.5, "end": 19.0, "text": "David will prepare the slide deck by Friday.", "speaker_id": "Speaker_3"},
        ]
