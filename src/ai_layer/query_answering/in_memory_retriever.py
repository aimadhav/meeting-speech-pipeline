import re

from ai_layer.common.config_loader import QueryAnsweringConfig
from ai_layer.models.analysis_models import AnalysisReport
from ai_layer.models.query_models import QueryIntent, RetrievedSnippet
from ai_layer.models.speaker_models import VerifiedTranscript


class InMemoryRetriever:
    def __init__(self, config: QueryAnsweringConfig) -> None:
        self._config = config

    def retrieve_relevant_turns(
        self,
        intent: QueryIntent,
        transcripts: list[VerifiedTranscript],
    ) -> list[RetrievedSnippet]:
        snippets: list[RetrievedSnippet] = []
        for transcript in transcripts:
            for turn in transcript.turns:
                score = self._score_text(intent, turn.text, turn.speaker_name)
                if score >= self._config.min_relevance_score:
                    snippets.append(
                        RetrievedSnippet(
                            snippet_id=f"{transcript.session_id}_{turn.turn_id}",
                            content=turn.text,
                            speaker_name=turn.speaker_name,
                            time_range=turn.time_range,
                            relevance_score=score,
                        )
                    )
        snippets.sort(key=lambda item: item.relevance_score, reverse=True)
        return snippets[: self._config.retrieval_top_k]

    def retrieve_relevant_insights(
        self,
        intent: QueryIntent,
        reports: list[AnalysisReport],
    ) -> list[RetrievedSnippet]:
        snippets: list[RetrievedSnippet] = []
        for report in reports:
            if intent.intent_category in {"fact", "general"}:
                snippets.extend(self._insights_from_facts(report))
            if intent.intent_category in {"decision", "general"}:
                snippets.extend(self._insights_from_decisions(report))
            if intent.intent_category in {"task", "general"}:
                snippets.extend(self._insights_from_tasks(report))

        filtered = [
            snippet
            for snippet in snippets
            if max(
                snippet.relevance_score,
                self._score_text(intent, snippet.content, snippet.speaker_name),
            )
            >= self._config.min_relevance_score
        ]
        filtered.sort(key=lambda item: item.relevance_score, reverse=True)
        return filtered[: self._config.retrieval_top_k]

    def _insights_from_facts(self, report: AnalysisReport) -> list[RetrievedSnippet]:
        return [
            RetrievedSnippet(
                snippet_id=fact.fact_id,
                content=fact.statement,
                speaker_name=fact.citation.speaker_name,
                time_range=fact.citation.time_range,
                relevance_score=0.8,
            )
            for fact in report.facts
        ]

    def _insights_from_decisions(self, report: AnalysisReport) -> list[RetrievedSnippet]:
        return [
            RetrievedSnippet(
                snippet_id=decision.decision_id,
                content=decision.decision,
                speaker_name=decision.citation.speaker_name,
                time_range=decision.citation.time_range,
                relevance_score=0.9,
            )
            for decision in report.decisions
        ]

    def _insights_from_tasks(self, report: AnalysisReport) -> list[RetrievedSnippet]:
        return [
            RetrievedSnippet(
                snippet_id=task.task_id,
                content=f"{task.assignee_name}: {task.task_description}",
                speaker_name=task.citation.speaker_name,
                time_range=task.citation.time_range,
                relevance_score=0.85,
            )
            for task in report.action_items
        ]

    @staticmethod
    def _score_text(intent: QueryIntent, text: str, speaker_name: str) -> float:
        score = 0.0
        lowered = text.lower()

        if intent.target_topic:
            topic_tokens = re.findall(r"[a-z0-9]+", intent.target_topic.lower())
            matches = sum(1 for token in topic_tokens if token in lowered)
            if topic_tokens:
                score += matches / len(topic_tokens)

        if intent.target_person and intent.target_person.lower() in speaker_name.lower():
            score += 0.5

        if intent.intent_category == "decision" and "decid" in lowered:
            score += 0.4
        if intent.intent_category == "task" and any(
            marker in lowered for marker in ("will", "prepare", "commit", "by friday")
        ):
            score += 0.4
        if intent.intent_category == "fact" and any(
            marker in lowered for marker in ("renewed", "contract", "on monday")
        ):
            score += 0.4

        return min(1.0, score)
