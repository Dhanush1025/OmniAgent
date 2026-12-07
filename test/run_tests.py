"""Automated tests using a MOCK OpenAI-compatible/Ollama server (no real API keys, no internet). Run: python test/run_tests.py"""
import os, sys, json, threading, tempfile, time, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['OMNI_DB'] = os.path.join(tempfile.gettempdir(), 'omni_test_%d.db' % time.time()); os.environ['SESSION_SECRET_KEY'] = 'k' * 64
from http.server import BaseHTTPRequestHandler, HTTPServer
class Mock(BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        b = json.dumps({'models': [{'name': 'llama3.2:latest'}, {'name': 'qwen3:latest'}]}).encode() if s.path == '/api/tags' else b'{}'; s.send_response(200 if s.path == '/api/tags' else 404); s.send_header('Content-Type', 'application/json'); s.end_headers(); s.wfile.write(b)
    def do_POST(s):
        j = json.loads(s.rfile.read(int(s.headers['Content-Length']))); last = j['messages'][-1]; usr = [m for m in j['messages'] if m['role'] == 'user'][-1]['content']
        def call(n, a): return {'choices': [{'message': {'content': None, 'tool_calls': [{'id': 'c1', 'type': 'function', 'function': {'name': n, 'arguments': json.dumps(a)}}]}}]}
        if last['role'] == 'tool': r = {'choices': [{'message': {'content': 'Tool said: ' + last['content'][:80]}}]}
        elif 'study' in usr.lower(): r = call('study_planner', {'subjects': [{'name': 'Maths', 'difficulty': 'hard'}, {'name': 'Physics'}, {'name': 'English', 'difficulty': 'easy'}], 'hours': 4})
        elif 'calc' in usr.lower(): r = call('calculator', {'expression': '(12+8)*3/4+sqrt(16)'})
        elif 'delete' in usr.lower(): r = call('task_manager', {'action': 'delete', 'id': 1})
        elif 'badargs' in usr.lower(): r = call('calculator', {})
        else: r = {'choices': [{'message': {'content': 'Hello from mock'}}]}
        b = json.dumps(r).encode(); s.send_response(200); s.send_header('Content-Type', 'application/json'); s.end_headers(); s.wfile.write(b)
mock = HTTPServer(('127.0.0.1', 0), Mock); threading.Thread(target=mock.serve_forever, daemon=True).start()
os.environ['OLLAMA_BASE_URL'] = 'http://127.0.0.1:%d' % mock.server_address[1]
import server as S
srv = S.make_server(0); threading.Thread(target=srv.serve_forever, daemon=True).start(); BASE = 'http://127.0.0.1:%d' % srv.server_address[1]
class Client:
    def __init__(s): s.ck = ''
    def req(s, m, u, b=None, headers=None):
        r = urllib.request.Request(BASE + u, data=json.dumps(b).encode() if b is not None else None, method=m, headers={'Content-Type': 'application/json', 'Cookie': s.ck, **(headers or {})})
        try: resp = urllib.request.urlopen(r)
        except urllib.error.HTTPError as e: resp = e
        sc = resp.headers.get('Set-Cookie')
        if sc: s.ck = sc.split(';')[0]
        t = resp.read().decode()
        try: j = json.loads(t)
        except Exception: j = t
        return resp.getcode() if hasattr(resp, 'getcode') else resp.code, j, t
    def chat(s, body):
        _, _, t = s.req('POST', '/api/chat', body); return [json.loads(x[6:]) for x in t.split('\n\n') if x.strip()]
ok_n = fail_n = 0
def ok(n, c, x=''):
    global ok_n, fail_n; print(('PASSED  ' if c else 'FAILED  ') + n + ('' if c else '  ' + str(x))); ok_n += bool(c); fail_n += not c
A, B = Client(), Client()
ok('unauthenticated API blocked', A.req('GET', '/api/conversations')[0] == 401)
ok('weak password rejected', A.req('POST', '/api/register', {'email': 'a@b.co', 'password': '123'})[0] == 400)
ok('register A', A.req('POST', '/api/register', {'email': 'a@b.co', 'password': 'password1'})[0] == 200); ok('register B', B.req('POST', '/api/register', {'email': 'b@b.co', 'password': 'password2'})[0] == 200)
ok('bad login rejected', Client().req('POST', '/api/login', {'email': 'a@b.co', 'password': 'wrong'})[0] == 401)
c, j, _ = A.req('PUT', '/api/settings', {'theme': 'light', 'accent': '#10b981', 'evil': 'x'}); ok('settings saved, unknown keys ignored', j.get('theme') == 'light' and 'evil' not in j)
ok('credential saved', A.req('PUT', '/api/credentials', {'name': 'OPENAI_API_KEY', 'value': 'sk-test-SECRET-123456'})[0] == 200)
c, j, t = A.req('GET', '/api/providers'); ok('key never returned in plaintext', 'SECRET-123456' not in t and next(p for p in j if p['id'] == 'openai')['configured'])
ok('invalid credential name rejected', A.req('PUT', '/api/credentials', {'name': 'PATH', 'value': 'x'})[0] == 400)
from omniagent.db import one; ok('credential stored encrypted in DB', 'SECRET' not in one('SELECT enc FROM credentials')['enc'])
ok('all 11 providers + built-in agent listed', len(j) == 12)
c, j, _ = A.req('POST', '/api/providers/ollama/test'); ok('Ollama connection test (mock)', j.get('ok') and j.get('models') == 2, j)
c, j, _ = A.req('GET', '/api/providers/ollama/models'); ok('Ollama model discovery lists llama3.2 & qwen3', [m['id'] for m in j['models']] == ['llama3.2:latest', 'qwen3:latest'])
c, j, t = A.req('POST', '/api/providers/openai/test'); ok('OpenAI test fails gracefully (no network) & hides key', j.get('ok') is False and 'SECRET' not in t, t)
tool = lambda cl, n, a, conf=False: cl.req('POST', '/api/tool', {'name': n, 'args': a, 'confirmed': conf})
c, j, _ = tool(A, 'calculator', {'expression': '2+3*4^2-sqrt(9)'}); ok('calculator exact', j['result']['result'] == 47, j)
ok('calculator rejects code injection', tool(A, 'calculator', {'expression': '__import__("os")'})[0] == 400)
c, j, _ = tool(A, 'study_planner', {'subjects': [{'name': 'Maths', 'difficulty': 'hard'}, {'name': 'Physics'}, {'name': 'English', 'difficulty': 'easy'}], 'hours': 4}); sp = j['result']
mins = sum(a['minutes'] for a in sp['allocation']); ok('study planner 4h: realistic allocation, hardest first', 190 <= mins <= 240 and sp['allocation'][0]['minutes'] >= sp['allocation'][2]['minutes'] and sp['schedule'][0]['subject'] in ('Maths',), sp['allocation'])
tid = tool(A, 'task_manager', {'action': 'add', 'title': 'Read ch.3', 'priority': 'high'})[1]['result']['id']
ok('task add/list', len(tool(A, 'task_manager', {'action': 'list'})[1]['result']['tasks']) == 1)
ok('task delete needs confirmation', tool(A, 'task_manager', {'action': 'delete', 'id': tid})[1]['status'] == 'needs_confirmation')
ok('user B cannot see/modify A tasks', len(tool(B, 'task_manager', {'action': 'list'})[1]['result']['tasks']) == 0 and tool(B, 'task_manager', {'action': 'complete', 'id': tid}, True)[0] == 400)
M = {'provider': 'ollama', 'model': 'llama3.2:latest'}
ev = A.chat({'message': 'Make a study plan for Maths, Physics and English with four hours', **M}); d = next((e for e in ev if e['t'] == 'done'), None)
ok('agent: calls REAL study_planner via provider tool-calling', d and any(s['type'] == 'tool_result' and s['tool'] == 'study_planner' and s['status'] == 'ok' for s in d['meta']['steps']) and 'Tool said' in d['reply'], ev)
ok('agent: reported steps are real (understand/plan/tool/verify/done)', d and all(any(s['type'] == t for s in d['meta']['steps']) for t in ['understanding', 'planning', 'tool_selected', 'tool_result', 'verifying', 'completed']))
ok('agent: answering provider recorded', d and d['meta']['providerName'] == 'Ollama (on your PC)'); ok('study plan persisted by agent tool', len(A.req('GET', '/api/study_plans')[1]) >= 2)
ev = A.chat({'message': 'calc please', **M}); ok('agent: calculator tool', any(s.get('tool') == 'calculator' and (s.get('result') or {}).get('result') == 19 for e in ev if e['t'] == 'done' for s in e['meta']['steps']))
ev = A.chat({'message': 'delete my task', **M}); d = next(e for e in ev if e['t'] == 'done'); ok('agent cannot run destructive action; held for UI confirmation', len(d['meta']['pending']) == 1 and len(tool(A, 'task_manager', {'action': 'list'})[1]['result']['tasks']) == 1)
ev = A.chat({'message': 'badargs', **M}); ok('agent: invalid tool args rejected by validation', any(s['type'] == 'tool_result' and s['status'] == 'error' and 'Missing required' in s['error'] for e in ev if e['t'] == 'done' for s in e['meta']['steps']))
ev = A.chat({'message': 'hi', 'provider': 'openai', 'model': 'x'}); ok('unreachable provider -> clear error, no silent switch', any(e['t'] == 'error' for e in ev) and not any(e['t'] == 'done' for e in ev))
ev = A.chat({'message': 'hi', 'provider': 'groq', 'model': 'x'}); ok('unconfigured provider error message', 'not configured' in next(e for e in ev if e['t'] == 'error')['error'])
ev = A.chat({'message': 'hi', 'provider': 'auto'}); d = next((e for e in ev if e['t'] == 'done'), None); ok('auto mode picks reachable provider & reports it', d and d['meta']['provider'] == 'ollama' and any(e['t'] == 'auto' for e in ev), ev)
cid = d['conv_id']; ok('user B cannot read A conversation', B.req('GET', '/api/conversations/%d/messages' % cid)[0] == 404)
ok('conversation memory persisted', len(A.req('GET', '/api/conversations/%d/messages' % cid)[1]) == 2)
ok('rename/clear/delete conversation', A.req('PATCH', '/api/conversations/%d' % cid, {'title': 'T'})[0] == 200 and A.req('DELETE', '/api/conversations/%d/messages' % cid)[0] == 200 and A.req('DELETE', '/api/conversations/%d' % cid)[0] == 200)
# built-in rule-based agent (no key, no model)
bi = {'provider': 'builtin'}
def bt(msg, tool_name):
    ev = A.chat({'message': msg, **bi}); d = next((e for e in ev if e['t'] == 'done'), None); return d, d and any(s.get('tool') == tool_name and s.get('status') == 'ok' for s in d['meta']['steps'])
d, k = bt('Make a study plan for Maths, Physics and English with four hours', 'study_planner'); ok('built-in agent: study plan with 3 subjects / 4h', k and 'Maths' in d['reply'] and '4h' in d['reply'], d and d['reply'])
d, k = bt('What is 15% of 2480?', 'calculator'); ok('built-in agent: percentage calculation = 372', k and '372' in d['reply'], d and d['reply'])
d, k = bt('Add a high priority task: finish CIA-3 report by Friday', 'task_manager'); ok('built-in agent: adds a real task', k and any(t['title'].startswith('Finish CIA-3') for t in tool(A, 'task_manager', {'action': 'list'})[1]['result']['tasks']), d and d['reply'])
d, k = bt('Analyze my productivity', 'productivity_analyzer'); ok('built-in agent: productivity analyzer', k)
d, k = bt('tell me a joke', 'x'); ok('built-in agent: honest fallback for unsupported requests', d and 'rule-based' in d['reply'])
c, j, _ = A.req('GET', '/api/overview'); ok('overview endpoint (dashboard data)', c == 200 and j['total'] >= 2 and len(j['chart']) == 7 and j['by_tool'])
ok('path traversal blocked', urllib.request.urlopen(urllib.request.Request(BASE + '/index.html')).getcode() == 200 and Client().req('GET', '/..%2f..%2fserver.py')[0] in (404, 401))
ok('CSRF: foreign Origin rejected', A.req('POST', '/api/tool', {'name': 'calculator', 'args': {'expression': '1'}}, {'Origin': 'http://evil.example'})[0] == 403)
lim = sum(1 for _ in range(12) if Client().req('POST', '/api/login', {'email': 'x@x.co', 'password': 'y'})[0] == 429); ok('login rate limiting', lim > 0)
ok('no raw key in /api/me', 'SECRET' not in A.req('GET', '/api/me')[2])
print('\n%d passed, %d failed' % (ok_n, fail_n)); sys.exit(1 if fail_n else 0)
