import json
import re
from typing import Any, Protocol


class LLMProvider(Protocol):
    def generate_text(self, prompt: str) -> str:
        ...

    def generate_structured_json(self, prompt: str) -> dict[str, Any]:
        ...


class MockLLMProvider:
    """Deterministic LLM mock for tests and offline development."""

    def generate_text(self, prompt: str) -> str:
        if "summarize" in prompt.lower() or "summary" in prompt.lower():
            return "Session summary generated from transcript and extracted insights."
        if "answer" in prompt.lower():
            return "Based on the conversation records, the team agreed on the discussed topic."
        return "Mock LLM response."

    def generate_structured_json(self, prompt: str) -> dict[str, Any]:
        lowered = prompt.lower()

        if "query intent" in lowered or "analyze intent" in lowered:
            if "launch" in lowered or "decide" in lowered:
                return {
                    "intent_category": "decision",
                    "target_person": None,
                    "target_topic": "launch date",
                }
            if "task" in lowered or "commit" in lowered:
                return {
                    "intent_category": "task",
                    "target_person": "Sarah",
                    "target_topic": "tasks",
                }
            return {
                "intent_category": "general",
                "target_person": None,
                "target_topic": None,
            }

        if "identity cue" in lowered or "self_intro" in lowered or "introduction" in lowered:
            return {
                "cues": [
                    {
                        "cue_type": "self_intro",
                        "detected_name": "Sarah",
                        "target_speaker_id": "Speaker_2",
                        "source_turn_id": "turn_2",
                        "confidence": 0.9,
                    }
                ]
            }

        if "structured conversation intelligence" in lowered or ("facts" in lowered and "decisions" in lowered and "action items" in lowered):
            return {
                "facts": [
                    {
                        "statement": "The client renewed the annual contract on Monday.",
                        "turn_id": "turn_2",
                    }
                ],
                "decisions": [
                    {
                        "decision": "The team decided to reschedule the launch date to October 15.",
                        "agreed_by": ["Sarah", "Alex"],
                        "turn_id": "turn_3",
                    }
                ],
                "action_items": [
                    {
                        "task_description": "Prepare the slide deck",
                        "assignee_name": "David",
                        "deadline": "Friday",
                        "turn_id": "turn_4",
                    }
                ],
            }

        if "extract facts" in lowered or "factual" in lowered:
            return {
                "facts": [
                    {
                        "statement": "The client renewed the annual contract on Monday.",
                        "turn_id": "turn_2",
                    }
                ]
            }

        if "extract decisions" in lowered:
            return {
                "decisions": [
                    {
                        "decision": "The team decided to reschedule the launch date to October 15.",
                        "agreed_by": ["Sarah", "Alex"],
                        "turn_id": "turn_3",
                    }
                ]
            }

        if "extract action items" in lowered:
            return {
                "action_items": [
                    {
                        "task_description": "Prepare the slide deck",
                        "assignee_name": "David",
                        "deadline": "Friday",
                        "turn_id": "turn_4",
                    }
                ]
            }

        if "normalize" in lowered:
            match = re.search(r"statement:\s*(.+)", prompt, re.IGNORECASE)
            statement = match.group(1).strip() if match else prompt
            return {"normalized_statement": statement}

        if "relationship" in lowered or "classify" in lowered:
            return {"relationship_type": "novel", "rationale": "No prior matching record found."}

        json_match = re.search(r"\{.*\}", prompt, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(0))
            except json.JSONDecodeError:
                pass

        return {}
