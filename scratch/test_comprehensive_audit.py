import urllib.request
import urllib.error
import json
import sys
import os

BASE_URL = "http://127.0.0.1:5000"

def get(path):
    try:
        req = urllib.request.Request(f"{BASE_URL}{path}")
        with urllib.request.urlopen(req, timeout=15) as res:
            return res.getcode(), json.loads(res.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8", errors="ignore"))
    except Exception as e:
        return 500, {"error": str(e)}

def post(path, payload):
    try:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"{BASE_URL}{path}",
            data=data,
            headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=30) as res:
            return res.getcode(), json.loads(res.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8", errors="ignore"))
    except Exception as e:
        return 500, {"error": str(e)}

passed_checks = 0
failed_checks = 0

def check(name, condition, extra_info=""):
    global passed_checks, failed_checks
    if condition:
        passed_checks += 1
        print(f"  [PASS] {name} {extra_info}")
    else:
        failed_checks += 1
        print(f"  [FAIL] {name} {extra_info}")

print("======================================================================")
print("       COMPREHENSIVE END-TO-END PLATFORM AUDIT & VERIFICATION         ")
print("======================================================================")

# 1. API Status
print("\n--- 1. Health & Status Check ---")
code, status_data = get("/api/status")
check("Status HTTP 200", code == 200, f"(code: {code})")
check("LLM Model configured", bool(status_data.get("llm_model")), f"model={status_data.get('llm_model')}")
check("Database exists", bool(status_data.get("database")), f"db={status_data.get('database')}")

# 2. Mode Switching
print("\n--- 2. Mode Switching Check ---")
code, mode_res = post("/api/set-mode", {"mode": "mock"})
check("Switch to mock mode", code == 200 and mode_res.get("mode") == "mock")
code, mode_res = post("/api/set-mode", {"mode": "gemini"})
check("Switch to gemini mode", code == 200 and mode_res.get("mode") == "gemini")
post("/api/set-mode", {"mode": "mock"}) # Reset to mock for deterministic testing

# 3. Sessions Endpoint
print("\n--- 3. Sessions List & Details ---")
code, sess_list = get("/api/sessions")
check("Sessions HTTP 200", code == 200)
sessions = sess_list.get("sessions", [])
check("Found sessions in DB", len(sessions) > 0, f"count={len(sessions)}")
if sessions:
    latest_id = sessions[0]["session_id"]
    code, s_detail = get(f"/api/sessions/{latest_id}")
    check("Session detail HTTP 200", code == 200)
    check("Session title present", bool(s_detail.get("title")), f"title='{s_detail.get('title')}'")

# 4. Knowledge Memory Graph
print("\n--- 4. Knowledge Memory Graph ---")
code, graph_data = get("/api/memory-graph")
check("Memory Graph HTTP 200", code == 200)
records = graph_data.get("records", [])
check("Memory graph records present", isinstance(records, list), f"records count={len(records)}")
check("Memory graph relations present", isinstance(graph_data.get("relationships") or graph_data.get("relations"), list))
check("Memory graph change_log present", isinstance(graph_data.get("change_log"), list))

# 5. Audio Sample Generator
print("\n--- 5. Audio Sample Generation ---")
code, gen_res = post("/api/generate-sample", {})
check("Sample Generation HTTP 200", code == 200, f"status={gen_res.get('status')}")
gen_path = gen_res.get("file_path", "")
check("Sample file exists on disk", os.path.exists(gen_path) if gen_path else False, f"path={gen_path}")

# 6. Ingest Multi-Speaker Transcript
print("\n--- 6. Multi-Speaker Transcript Ingestion ---")
test_transcript = """Dr. Aris Thorne: Good morning team. Today we need to lock down the telemetry calibration and thermal cooling architecture.
Elena Vance: We tested the cryogenic cooling valves yesterday. They operated within nominal thresholds up to 450 Kelvin.
Marcus Brody: Excellent. I will redesign the secondary heat exchanger manifold by next Tuesday to handle the higher flow rate.
Dr. Aris Thorne: We have agreed and decided that the orbital launch window is officially confirmed for November 14th.
Elena Vance: Understood. I will prepare the telemetry sensor integration package by Friday."""

code, ingest_res = post("/api/analyze-transcript", {
    "transcript_text": test_transcript,
    "title": "Orbital Cryogenics & Launch Readiness Review",
    "mode": "mock",
    "sync": True
})
check("Ingest transcript HTTP 200", code == 200, f"session_id={ingest_res.get('session_id')}")
new_session_id = ingest_res.get("session_id")

if new_session_id:
    # 7. Diarization & Extraction Verification
    print("\n--- 7. Diarization, Speaker Parsing & Insight Extraction ---")
    code, new_sess = get(f"/api/sessions/{new_session_id}")
    check("Fetch new session detail HTTP 200", code == 200)
    
    turns = new_sess.get("transcript", [])
    speakers = set(t.get("speaker_name") or t.get("speaker") or "" for t in turns if t.get("speaker_name") or t.get("speaker"))
    check("Multi-speaker diarization extracted 3 speakers", len(speakers) >= 3, f"speakers={speakers}")
    check("Dr. Aris Thorne detected", any("Aris" in s for s in speakers if s))
    check("Elena Vance detected", any("Elena" in s for s in speakers if s))
    check("Marcus Brody detected", any("Marcus" in s for s in speakers if s))
    
    decisions = new_sess.get("decisions", [])
    check("Decisions extracted", len(decisions) >= 1, f"count={len(decisions)}: {[d.get('decision') or d.get('content') for d in decisions]}")
    
    action_items = new_sess.get("action_items", [])
    check("Action items extracted", len(action_items) >= 1, f"count={len(action_items)}")
    marcus_task = any("Marcus" in (a.get("assignee") or a.get("assignee_name") or "") or "exchanger" in (a.get("task") or a.get("task_description") or "").lower() for a in action_items)
    check("Marcus Brody task extracted", marcus_task, f"tasks={[(a.get('assignee_name') or a.get('assignee'), a.get('task_description') or a.get('task'), a.get('deadline') or a.get('due_date')) for a in action_items]}")
    
    facts = new_sess.get("facts", [])
    check("Facts extracted", len(facts) >= 1, f"count={len(facts)}")

    # 8. Single-Session RAG Query Answering
    print("\n--- 8. Single-Session RAG Query Answering ---")
    # Query 1: Marcus Brody's task
    code, q1 = post("/api/query", {
        "query": "What task was assigned to Marcus Brody and when is it due?",
        "session_id": new_session_id,
        "mode": "mock"
    })
    check("Query 1 HTTP 200", code == 200)
    check("Query 1 is_found is True", q1.get("is_found") is True)
    check("Query 1 citations non-empty", len(q1.get("citations", [])) > 0, f"citations={len(q1.get('citations', []))}")
    check("Query 1 mentions Marcus or heat exchanger", 
          "marcus" in q1.get("answer", "").lower() or "exchanger" in q1.get("answer", "").lower(),
          f"answer snippet: {q1.get('answer', '')[:120]}")

    # Query 2: Launch decision
    code, q2 = post("/api/query", {
        "query": "What was decided about the launch window?",
        "session_id": new_session_id,
        "mode": "mock"
    })
    check("Query 2 HTTP 200", code == 200)
    check("Query 2 is_found is True", q2.get("is_found") is True)
    check("Query 2 citations non-empty", len(q2.get("citations", [])) > 0)
    check("Query 2 mentions November 14th or launch",
          "november" in q2.get("answer", "").lower() or "launch" in q2.get("answer", "").lower(),
          f"answer snippet: {q2.get('answer', '')[:120]}")

# 9. Workspace-Wide RAG Query Answering
print("\n--- 9. Workspace-Wide RAG Query Answering (Cross-Session) ---")
code, q_ws = post("/api/query", {
    "query": "What was discussed about RANSAC or spatial mapping?",
    "session_id": None,
    "mode": "mock"
})
check("Workspace query HTTP 200", code == 200)
check("Workspace query is_found is True", q_ws.get("is_found") is True)
check("Workspace query has citations", len(q_ws.get("citations", [])) > 0, f"citations count={len(q_ws.get('citations', []))}")
check("Workspace query cites Rahul or Aman", 
      any("Rahul" in c.get("speaker", "") or "Aman" in c.get("speaker", "") for c in q_ws.get("citations", [])),
      f"cited speakers={[c.get('speaker') for c in q_ws.get('citations', [])]}")

# 10. Fallback / Unrelated Query Check
print("\n--- 10. Unrelated Query Fallback Check ---")
code, q_unrel = post("/api/query", {
    "query": "What is the recipe for chocolate blueberry cheesecake on Mars?",
    "session_id": None,
    "mode": "mock"
})
check("Unrelated query HTTP 200", code == 200)
check("Unrelated query is_found is False", q_unrel.get("is_found") is False)
check("Unrelated query has no hallucinated citations", len(q_unrel.get("citations", [])) == 0)

# Summary
print("\n======================================================================")
print(f"AUDIT SUMMARY: {passed_checks} PASSED, {failed_checks} FAILED")
print("======================================================================")

if failed_checks > 0:
    sys.exit(1)
else:
    sys.exit(0)
