from dataclasses import dataclass, field

from ai_layer.models.base_models import TimeRange


@dataclass
class AudioClip:
    clip_id: str
    audio_path: str
    preliminary_speaker_id: str
    time_range: TimeRange


@dataclass
class RawUtterance:
    utterance_id: str
    speaker_id: str
    text: str
    time_range: TimeRange
    audio_path: str


@dataclass
class StitchedTurn:
    turn_id: str
    speaker_id: str
    text: str
    time_range: TimeRange
    source_utterance_ids: list[str] = field(default_factory=list)


@dataclass
class STTTranscriptOutput:
    session_id: str
    turns: list[StitchedTurn] = field(default_factory=list)
    raw_utterances: list[RawUtterance] = field(default_factory=list)
