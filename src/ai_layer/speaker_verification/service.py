from ai_layer.common.config_loader import SpeakerVerificationConfig
from ai_layer.common.llm_provider import LLMProvider
from ai_layer.models.speaker_models import SpeakerProfile, VerifiedTranscript, VerifiedTurn
from ai_layer.models.transcription_models import STTTranscriptOutput
from ai_layer.speaker_verification.confidence_scorer import SpeakerConfidenceScorer
from ai_layer.speaker_verification.cue_extractor import IdentityCueExtractor
from ai_layer.speaker_verification.identity_resolver import IdentityResolver


class SpeakerVerificationService:
    def __init__(self, llm_provider: LLMProvider, config: SpeakerVerificationConfig) -> None:
        self._cue_extractor = IdentityCueExtractor(llm_provider)
        self._identity_resolver = IdentityResolver()
        self._confidence_scorer = SpeakerConfidenceScorer(config)

    def verify_speakers(
        self,
        transcript: STTTranscriptOutput,
        registered_profiles: list[SpeakerProfile],
    ) -> VerifiedTranscript:
        cues = self._cue_extractor.extract_cues_from_turns(transcript.turns)
        preliminary_ids = list({turn.speaker_id for turn in transcript.turns})
        speaker_names, _, reassignments = self._identity_resolver.resolve_identities(
            cues,
            registered_profiles,
            preliminary_ids,
        )

        for profile in registered_profiles:
            self._confidence_scorer.compute_confidence(profile, cues)

        verified_turns = [
            VerifiedTurn(
                turn_id=turn.turn_id,
                speaker_id=turn.speaker_id,
                speaker_name=speaker_names.get(turn.speaker_id, turn.speaker_id),
                text=turn.text,
                time_range=turn.time_range,
            )
            for turn in transcript.turns
        ]

        return VerifiedTranscript(
            session_id=transcript.session_id,
            turns=verified_turns,
            reassignments=reassignments,
        )
