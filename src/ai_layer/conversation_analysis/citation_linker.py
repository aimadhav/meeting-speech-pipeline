from ai_layer.models.analysis_models import UtteranceCitation
from ai_layer.models.speaker_models import VerifiedTurn


class CitationLinker:
    @staticmethod
    def find_matching_turn(turns: list[VerifiedTurn], turn_id: str) -> VerifiedTurn | None:
        for turn in turns:
            if turn.turn_id == turn_id:
                return turn
        return None

    @staticmethod
    def link_citation(turn: VerifiedTurn) -> UtteranceCitation:
        return UtteranceCitation(
            turn_id=turn.turn_id,
            speaker_name=turn.speaker_name,
            time_range=turn.time_range,
            spoken_text=turn.text,
        )
