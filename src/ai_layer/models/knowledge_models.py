from dataclasses import dataclass, field
from typing import Literal

RelationshipType = Literal["novel", "reinforce", "supersede", "contradict", "elaborate"]


@dataclass
class KnowledgeRecord:
    record_id: str
    record_type: str  # 'fact', 'decision', 'action_item'
    statement: str
    session_id: str
    source_turn_id: str
    status: str = "active"  # 'active', 'superseded', 'flagged'
    related_record_ids: list[str] = field(default_factory=list)


@dataclass
class ChangeLogEntry:
    entry_id: str
    record_id: str
    action: str
    session_id: str
    details: str = ""


@dataclass
class KnowledgeRelationship:
    relationship_id: str
    source_record_id: str
    target_record_id: str
    relationship_type: str
    rationale: str = ""


@dataclass
class KnowledgeStore:
    records: list[KnowledgeRecord] = field(default_factory=list)
    change_log: list[ChangeLogEntry] = field(default_factory=list)
    relationships: list[KnowledgeRelationship] = field(default_factory=list)
