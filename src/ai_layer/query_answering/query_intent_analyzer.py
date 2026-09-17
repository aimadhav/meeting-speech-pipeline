from ai_layer.common.llm_provider import LLMProvider
from ai_layer.models.query_models import QueryIntent, QueryIntentCategory, UserQuery


class QueryIntentAnalyzer:
    def __init__(self, llm_provider: LLMProvider) -> None:
        self._llm_provider = llm_provider

    def analyze_intent(self, user_query: UserQuery) -> QueryIntent:
        prompt = (
            "Analyze query intent and extract entities.\n"
            f"Query: {user_query.query_text}\n"
            'Return JSON: {"intent_category": "decision|task|fact|general", '
            '"target_person": "...", "target_topic": "..."}'
        )
        payload = self._llm_provider.generate_structured_json(prompt)
        category = payload.get("intent_category", "general")
        if category not in {"decision", "task", "fact", "general"}:
            category = self._heuristic_category(user_query.query_text)
        return QueryIntent(
            intent_category=category,  # type: ignore[arg-type]
            target_person=payload.get("target_person"),
            target_topic=payload.get("target_topic"),
        )

    @staticmethod
    def _heuristic_category(query_text: str) -> QueryIntentCategory:
        lowered = query_text.lower()
        if "decide" in lowered or "decision" in lowered:
            return "decision"
        if "task" in lowered or "commit" in lowered:
            return "task"
        if "fact" in lowered or "when" in lowered or "what happened" in lowered:
            return "fact"
        return "general"
