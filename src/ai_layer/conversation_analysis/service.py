from ai_layer.common.config_loader import ConversationAnalysisConfig
from ai_layer.common.llm_provider import LLMProvider
from ai_layer.conversation_analysis.action_item_extractor import ActionItemExtractor
from ai_layer.conversation_analysis.citation_linker import CitationLinker
from ai_layer.conversation_analysis.decision_extractor import DecisionExtractor
from ai_layer.conversation_analysis.fact_extractor import FactExtractor
from ai_layer.conversation_analysis.statement_normalizer import StatementNormalizer
from ai_layer.models.analysis_models import (
    ActionItem,
    AnalysisReport,
    ExtractedDecision,
    ExtractedFact,
)
from ai_layer.models.base_models import SessionMetadata
from ai_layer.models.speaker_models import VerifiedTranscript


class ConversationAnalysisService:
    def __init__(self, llm_provider: LLMProvider, config: ConversationAnalysisConfig) -> None:
        self._config = config
        self._fact_extractor = FactExtractor(llm_provider)
        self._decision_extractor = DecisionExtractor(llm_provider)
        self._action_item_extractor = ActionItemExtractor(llm_provider)
        self._normalizer = StatementNormalizer(llm_provider, config.enable_normalization)
        self._citation_linker = CitationLinker()

    def analyze_conversation(
        self,
        verified_transcript: VerifiedTranscript,
        session_metadata: SessionMetadata,
    ) -> AnalysisReport:
        turns = verified_transcript.turns
        context_window = " ".join(turn.text for turn in turns[:3])

        raw_facts = self._fact_extractor.extract_facts(turns)[: self._config.max_facts_per_session]
        raw_decisions = self._decision_extractor.extract_decisions(turns)
        raw_action_items = self._action_item_extractor.extract_action_items(turns)

        facts: list[ExtractedFact] = []
        for index, item in enumerate(raw_facts, start=1):
            turn = self._citation_linker.find_matching_turn(turns, item["turn_id"])
            if turn is None:
                continue
            statement = self._normalizer.normalize_to_self_contained(
                item["statement"],
                turn.speaker_name,
                context_window,
            )
            facts.append(
                ExtractedFact(
                    fact_id=f"fact_{session_metadata.session_id}_{index}",
                    statement=statement,
                    citation=self._citation_linker.link_citation(turn),
                )
            )

        decisions: list[ExtractedDecision] = []
        for index, item in enumerate(raw_decisions, start=1):
            turn = self._citation_linker.find_matching_turn(turns, str(item["turn_id"]))
            if turn is None:
                continue
            decision_text = self._normalizer.normalize_to_self_contained(
                str(item["decision"]),
                turn.speaker_name,
                context_window,
            )
            decisions.append(
                ExtractedDecision(
                    decision_id=f"decision_{session_metadata.session_id}_{index}",
                    decision=decision_text,
                    agreed_by=[str(name) for name in item.get("agreed_by", [])],
                    citation=self._citation_linker.link_citation(turn),
                )
            )

        action_items: list[ActionItem] = []
        for index, item in enumerate(raw_action_items, start=1):
            turn = self._citation_linker.find_matching_turn(turns, str(item["turn_id"]))
            if turn is None:
                continue
            task_description = self._normalizer.normalize_to_self_contained(
                str(item["task_description"]),
                str(item.get("assignee_name", turn.speaker_name)),
                context_window,
            )
            action_items.append(
                ActionItem(
                    task_id=f"task_{session_metadata.session_id}_{index}",
                    task_description=task_description,
                    assignee_name=str(item.get("assignee_name", "Unassigned")),
                    deadline=item.get("deadline") if item.get("deadline") else None,
                    citation=self._citation_linker.link_citation(turn),
                )
            )

        return AnalysisReport(
            session_id=verified_transcript.session_id,
            facts=facts,
            decisions=decisions,
            action_items=action_items,
        )
