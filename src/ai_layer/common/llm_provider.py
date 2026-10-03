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
            lowered = prompt.lower()
            if "evidence:" in lowered:
                idx = lowered.find("evidence:") + len("evidence:")
                rest = prompt[idx:].split("If the evidence")[0]
                lines = [line.strip().lstrip("- ").strip() for line in rest.splitlines() if line.strip().startswith("-")]
                if lines:
                    return "Based on the conversation: " + "; ".join(lines[:3]) + "."
            return "Based on the conversation records, the team agreed on the discussed topic."
        return "Mock LLM response."

    def generate_structured_json(self, prompt: str) -> dict[str, Any]:
        lowered = prompt.lower()

        if "query intent" in lowered or "analyze intent" in lowered:
            query_line = ""
            for line in prompt.splitlines():
                if line.lower().startswith("query:"):
                    query_line = line[6:].strip().lower()
                    break
            target_q = query_line if query_line else lowered

            if "launch" in target_q or "decide" in target_q or "decision" in target_q:
                return {
                    "intent_category": "decision",
                    "target_person": None,
                    "target_topic": "launch date" if "launch" in target_q else None,
                }
            if "task" in target_q or "commit" in target_q or "action" in target_q or "deadline" in target_q or "redesign" in target_q:
                person = None
                for candidate in ["Sarah", "David", "Marcus", "Elena", "Aris", "Rahul", "Aman", "Alex"]:
                    if candidate.lower() in target_q:
                        person = candidate
                        break
                return {
                    "intent_category": "task",
                    "target_person": person,
                    "target_topic": "tasks",
                }
            if "ransac" in target_q or "spatial" in target_q or "mapping" in target_q:
                person = "Rahul" if "rahul" in target_q else None
                return {
                    "intent_category": "general",
                    "target_person": person,
                    "target_topic": "RANSAC",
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
            facts = []
            for line in prompt.split("\n"):
                match = re.search(r"\[(turn_\w+)\]\s*([^:]+):\s*(.*)", line)
                if match:
                    t_id, spk, text = match.group(1), match.group(2).strip(), match.group(3).strip()
                    if any(w in text.lower() for w in ["renewed", "tested", "operated", "verified", "calibrated", "threshold", "contract"]):
                        facts.append({
                            "statement": text,
                            "turn_id": t_id,
                        })
            if facts:
                return {"facts": facts}
            return {
                "facts": [
                    {
                        "statement": "The client renewed the annual contract on Monday.",
                        "turn_id": "turn_2",
                    }
                ]
            }

        if "extract decisions" in lowered:
            decisions = []
            for line in prompt.split("\n"):
                match = re.search(r"\[(turn_\w+)\]\s*([^:]+):\s*(.*)", line)
                if match:
                    t_id, spk, text = match.group(1), match.group(2).strip(), match.group(3).strip()
                    if any(w in text.lower() for w in ["decid", "agreed", "confirmed", "scheduled", "launch"]):
                        decisions.append({
                            "decision": text,
                            "agreed_by": [spk] if "i " in text.lower() else ["team", spk],
                            "turn_id": t_id,
                        })
            if decisions:
                return {"decisions": decisions}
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
            items = []
            for line in prompt.split("\n"):
                match = re.search(r"\[(turn_\w+)\]\s*([^:]+):\s*(.*)", line)
                if match:
                    t_id, spk, text = match.group(1), match.group(2).strip(), match.group(3).strip()
                    task_match = re.search(r"(?:I\s+will|will)\s+([^.]+?)(?:\s+by\s+([^.]+))?(?:\.|$)", text, re.IGNORECASE)
                    if task_match:
                        task_desc = task_match.group(1).strip()
                        deadline = task_match.group(2).strip() if task_match.group(2) else None
                        assignee = spk
                        if text.lower().startswith("david will"):
                            assignee = "David"
                        items.append({
                            "task_description": task_desc[:1].upper() + task_desc[1:],
                            "assignee_name": assignee,
                            "deadline": deadline,
                            "turn_id": t_id,
                        })
            if items:
                return {"action_items": items}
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
