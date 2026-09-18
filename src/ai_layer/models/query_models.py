from dataclasses import dataclass, field
from typing import Literal

from ai_layer.models.base_models import TimeRange

QueryIntentCategory = Literal["decision", "task", "fact", "general"]


@dataclass
class UserQuery:
    query_text: str
    target_session_id: str | None = None


@dataclass
class QueryIntent:
    intent_category: QueryIntentCategory = "general"
    target_person: str | None = None
    target_topic: str | None = None


@dataclass
class RetrievedSnippet:
    snippet_id: str
    content: str
    speaker_name: str
    time_range: TimeRange
    relevance_score: float = 0.0


@dataclass
class AnswerCitation:
    speaker_name: str
    timestamp_str: str
    verbatim_quote: str


@dataclass
class QueryAnswer:
    answer_text: str
    citations: list[AnswerCitation] = field(default_factory=list)
    is_found: bool = True
