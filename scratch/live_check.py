import urllib.request
import json

BASE = 'http://127.0.0.1:5000'

def get(p):
    with urllib.request.urlopen(f'{BASE}{p}', timeout=10) as r:
        return json.loads(r.read())

def post(p, d):
    req = urllib.request.Request(f'{BASE}{p}', json.dumps(d).encode(), {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())

print('=' * 60)
print('  LIVE RUNTIME CHECK — ALL FLOWS')
print('=' * 60)

# 1. Status
status = get('/api/status')
print(f'\n[1] API Status: mode={status["mode"]} model={status["llm_model"]} sessions={status["sessions_count"]}')

# 2. Latest session
sessions = get('/api/sessions')['sessions']
latest = sessions[0]
print(f'\n[2] Latest Session: [{latest["session_id"]}]')
print(f'    title="{latest["title"]}"  status={latest["status"]}')
print(f'    turns={latest["turn_count"]}  facts={latest["fact_count"]}  tasks={latest["task_count"]}')

# 3. Drill into session details
sess = get(f'/api/sessions/{latest["session_id"]}')
speakers = list(set(t["speaker_name"] for t in sess["transcript"] if t.get("speaker_name")))
print(f'\n[3] Session Detail:')
print(f'    Speakers: {speakers}')
print(f'    Decisions ({len(sess["decisions"])}): {[d["decision"][:70] for d in sess["decisions"]]}')
print(f'    Tasks ({len(sess["action_items"])}):', )
for a in sess["action_items"]:
    print(f'      - [{a["assignee_name"]}] {a["task_description"][:50]} (due: {a["deadline"]})')
print(f'    Facts ({len(sess["facts"])}): {[f["statement"][:70] for f in sess["facts"]]}')
print(f'    Summary: {sess["summary"]["overview"][:100]}')

# 4. Memory Graph
mg = get('/api/memory-graph')
active = [r for r in mg['records'] if r['status'] == 'active']
superseded = [r for r in mg['records'] if r['status'] == 'superseded']
print(f'\n[4] Memory Graph:')
print(f'    total={len(mg["records"])} active={len(active)} superseded={len(superseded)}')
print(f'    relations={len(mg["relations"])}  change_log_entries={len(mg["change_log"])}')

# 5. Single-session RAG
sid = latest['session_id']
q1 = post('/api/query', {'query': 'What task was assigned to Marcus Brody?', 'session_id': sid, 'mode': 'mock'})
print(f'\n[5] Single-Session RAG (Marcus task):')
print(f'    is_found={q1["is_found"]}  citations={len(q1["citations"])}')
print(f'    answer: {q1["answer_text"][:120]}')
for c in q1["citations"]:
    print(f'    cite: [{c["speaker_name"]} @ {c["timestamp_str"]}] "{c["verbatim_quote"][:60]}"')

# 6. Single-session RAG — launch decision
q2 = post('/api/query', {'query': 'What was decided about the orbital launch window?', 'session_id': sid, 'mode': 'mock'})
print(f'\n[6] Single-Session RAG (launch decision):')
print(f'    is_found={q2["is_found"]}  citations={len(q2["citations"])}')
print(f'    answer: {q2["answer_text"][:120]}')

# 7. Cross-session workspace RAG
q3 = post('/api/query', {'query': 'What was discussed about RANSAC or spatial mapping?', 'session_id': None, 'mode': 'mock'})
print(f'\n[7] Workspace-Wide RAG (RANSAC):')
print(f'    is_found={q3["is_found"]}  citations={len(q3["citations"])}')
print(f'    cited speakers: {[c["speaker_name"] for c in q3["citations"]]}')
print(f'    answer: {q3["answer_text"][:120]}')

# 8. Unrelated query fallback
q4 = post('/api/query', {'query': 'What is the recipe for banana cake on the moon?', 'session_id': None, 'mode': 'mock'})
print(f'\n[8] Unrelated Query Fallback:')
print(f'    is_found={q4["is_found"]}  citations={len(q4["citations"])}')
print(f'    answer: {q4["answer_text"][:100]}')

# 9. Mode switching
m1 = post('/api/set-mode', {'mode': 'gemini'})
m2 = post('/api/set-mode', {'mode': 'mock'})
print(f'\n[9] Mode switching: gemini->{m1["mode"]}  back->{m2["mode"]}')

# 10. Sample generation
gen = post('/api/generate-sample', {})
import os
wav_exists = os.path.exists(gen.get('file_path', ''))
print(f'\n[10] Audio Sample: status={gen["status"]}  file_exists={wav_exists}  path={gen.get("file_path")}')

print('\n' + '=' * 60)
print('  ALL LIVE CHECKS COMPLETE')
print('=' * 60)
