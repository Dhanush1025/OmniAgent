"""OmniAgent web server - Python standard library only (http.server). Run: python server.py"""
import json, os, re, secrets, sys, threading, time, mimetypes, datetime
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
from omniagent import config; config.load()
from omniagent.db import q, one, run, now
from omniagent import security as sec, providers as P
from omniagent.agent import run_agent, pick_auto
from omniagent.tools import execute, TOOLS
PUB = os.path.join(config.ROOT, 'public'); ROUTES = []; HITS = {}; HLOCK = threading.Lock()
def limited(key, mx, win=60):
    t = time.time()
    with HLOCK: a = [x for x in HITS.get(key, []) if t - x < win] + [t]; HITS[key] = a
    return len(a) > mx
def route(method, pattern, public=False):
    def deco(fn): ROUTES.append((method, re.compile('^' + re.sub(r':(\w+)', r'(?P<\1>[^/]+)', pattern) + '$'), fn, public)); return fn
    return deco
def user_cfg(uid):
    cfg = {k: os.environ[k] for k in P.ALL_KEYS + ['OLLAMA_BASE_URL', 'OLLAMA_MODEL'] if os.environ.get(k)}
    for r in q('SELECT name,enc FROM credentials WHERE user_id=?', uid):
        try: cfg[r['name']] = sec.decrypt(r['enc'])
        except Exception: pass
    st = settings(uid)
    if st.get('ollamaUrl'): cfg['OLLAMA_BASE_URL'] = st['ollamaUrl']
    return cfg
def settings(uid): return {r['k']: json.loads(r['v']) for r in q('SELECT k,v FROM settings WHERE user_id=?', uid)}
def mask(v): return '' if not v else (v[:3] + '••••••' + v[-2:] if len(v) > 8 else '••••••')
def own_conv(uid, cid): return cid and one('SELECT * FROM conversations WHERE id=? AND user_id=?', cid, uid)
class Err(Exception):
    def __init__(s, code, msg): s.code, s.msg = code, msg
class H(BaseHTTPRequestHandler):
    server_version = 'OmniAgent'; sessions_cookie = None
    def log_message(self, *a): pass
    def send_json(self, code, obj):
        b = json.dumps(obj, default=str).encode(); self.send_response(code); self.sec_headers(); self.send_header('Content-Type', 'application/json')
        if self.sessions_cookie: self.send_header('Set-Cookie', self.sessions_cookie)
        self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def sec_headers(self):
        for k, v in (('X-Content-Type-Options', 'nosniff'), ('X-Frame-Options', 'DENY'), ('Referrer-Policy', 'same-origin'), ('Content-Security-Policy', "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'")): self.send_header(k, v)
    def cookie(self): return dict(c.split('=', 1) for c in (self.headers.get('Cookie') or '').split('; ') if '=' in c)
    def user(self):
        t = self.cookie().get('sid'); s = t and one('SELECT s.user_id,s.expires,u.email,u.name FROM sessions s JOIN users u ON u.id=s.user_id WHERE token=?', t)
        return {'id': s['user_id'], 'email': s['email'], 'name': s['name']} if s and s['expires'] > now() else None
    def set_session(self, uid):
        t = secrets.token_hex(32); run('INSERT INTO sessions VALUES(?,?,?)', t, uid, now() + 7 * 864000 * 100); self.sessions_cookie = 'sid=%s; HttpOnly; SameSite=Strict; Path=/; Max-Age=%d' % (t, 7 * 86400)
    def handle_any(self, method):
        url = urlparse(self.path)
        if url.path.startswith('/api/'):
            for m, rx, fn, public in ROUTES:
                mt = rx.match(url.path)
                if m == method and mt:
                    try:
                        u = self.user()
                        if not public and not u: return self.send_json(401, {'error': 'Login required'})
                        if method != 'GET':
                            o = self.headers.get('Origin')
                            if o and urlparse(o).netloc != self.headers.get('Host'): return self.send_json(403, {'error': 'Bad origin'})
                        b = {}
                        if method in ('POST', 'PUT', 'PATCH'):
                            n = int(self.headers.get('Content-Length') or 0)
                            if n > 1_000_000: raise Err(413, 'Body too large')
                            try: b = json.loads(self.rfile.read(n) or b'{}')
                            except ValueError: raise Err(400, 'Invalid JSON')
                        return fn(self, u, b, mt.groupdict())
                    except Err as e: return self.send_json(e.code, {'error': e.msg})
                    except (BrokenPipeError, ConnectionResetError): return
                    except Exception as e:
                        if os.environ.get('DEBUG'): import traceback; traceback.print_exc()
                        return self.send_json(500, {'error': 'Server error'})
            return self.send_json(404, {'error': 'Not found'})
        rel = 'index.html' if url.path == '/' else url.path.lstrip('/'); f = os.path.normpath(os.path.join(PUB, rel))
        if not f.startswith(PUB) or not os.path.isfile(f): self.send_response(404); self.end_headers(); self.wfile.write(b'Not found'); return
        d = open(f, 'rb').read(); self.send_response(200); self.sec_headers(); self.send_header('Content-Type', (mimetypes.guess_type(f)[0] or 'application/octet-stream') + '; charset=utf-8'); self.send_header('Content-Length', str(len(d))); self.end_headers(); self.wfile.write(d)
    do_GET = lambda s: s.handle_any('GET'); do_POST = lambda s: s.handle_any('POST'); do_PUT = lambda s: s.handle_any('PUT'); do_DELETE = lambda s: s.handle_any('DELETE'); do_PATCH = lambda s: s.handle_any('PATCH')
# ---------------- auth ----------------
@route('POST', '/api/register', True)
def register(h, u, b, p):
    if limited('reg' + h.client_address[0], 10): raise Err(429, 'Too many attempts')
    em = (b.get('email') or '').lower()
    if not re.match(r'^\S+@\S+\.\S+$', em) or len(b.get('password') or '') < 8: raise Err(400, 'Valid email and password (8+ chars) required')
    if one('SELECT 1 FROM users WHERE email=?', em): raise Err(409, 'Email already registered')
    uid = run('INSERT INTO users(email,name,pw,created) VALUES(?,?,?,?)', em, (b.get('name') or '')[:60], sec.hash_pw(b['password']), now()); h.set_session(uid); h.send_json(200, {'id': uid, 'email': em})
@route('POST', '/api/login', True)
def login(h, u, b, p):
    if limited('login' + h.client_address[0], 10): raise Err(429, 'Too many attempts, wait a minute')
    r = one('SELECT * FROM users WHERE email=?', (b.get('email') or '').lower())
    if not r or not sec.verify_pw(b.get('password') or '', r['pw']): raise Err(401, 'Invalid email or password')
    h.set_session(r['id']); h.send_json(200, {'id': r['id'], 'email': r['email']})
@route('POST', '/api/logout', True)
def logout(h, u, b, p): run('DELETE FROM sessions WHERE token=?', h.cookie().get('sid', '')); h.sessions_cookie = 'sid=; Max-Age=0; Path=/'; h.send_json(200, {'ok': 1})
@route('GET', '/api/me', True)
def me(h, u, b, p): h.send_json(200, {'user': u, 'settings': settings(u['id']) if u else {}})
ALLOWED = {'theme', 'accent', 'provider', 'models', 'autoPrefs', 'ollamaUrl'}
@route('PUT', '/api/settings')
def put_settings(h, u, b, p):
    if 'ollamaUrl' in b and b['ollamaUrl'] and not re.match(r'^https?://[\w.\-:\[\]]+(/.*)?$', str(b['ollamaUrl'])): raise Err(400, 'Ollama address must look like http://localhost:11434')
    for k, v in b.items():
        if k in ALLOWED: run('INSERT OR REPLACE INTO settings VALUES(?,?,?)', u['id'], k, json.dumps(v))
    h.send_json(200, settings(u['id']))
# ---------------- providers / credentials ----------------
@route('GET', '/api/providers')
def providers(h, u, b, p):
    cfg = user_cfg(u['id']); h.send_json(200, [{'id': i, 'name': x['name'], 'local': bool(x.get('local')), 'configured': P.configured(i, cfg), 'keys': [{'name': k, 'masked': mask(cfg.get(k)), 'set': bool(cfg.get(k))} for k in x['keys']], **({'values': {'OLLAMA_BASE_URL': cfg.get('OLLAMA_BASE_URL') or 'http://localhost:11434', 'OLLAMA_MODEL': cfg.get('OLLAMA_MODEL') or 'llama3.2'}} if i == 'ollama' else {})} for i, x in P.C.items()])
@route('PUT', '/api/credentials')
def put_cred(h, u, b, p):
    v = b.get('value')
    if b.get('name') == 'OLLAMA_BASE_URL' and not re.match(r'^https?://[\w.\-:\[\]]+(/.*)?$', str(v or '')): raise Err(400, 'Ollama address must look like http://localhost:11434')
    if b.get('name') not in P.ALL_KEYS + ['OLLAMA_BASE_URL', 'OLLAMA_MODEL'] or not isinstance(v, str) or not v.strip() or len(v) > 500: raise Err(400, 'Invalid credential')
    run('INSERT OR REPLACE INTO credentials VALUES(?,?,?)', u['id'], b['name'], sec.encrypt(v.strip())); h.send_json(200, {'ok': 1})
@route('DELETE', '/api/credentials/:name')
def del_cred(h, u, b, p): run('DELETE FROM credentials WHERE user_id=? AND name=?', u['id'], p['name']); h.send_json(200, {'ok': 1})
@route('POST', '/api/providers/:id/test')
def test_provider(h, u, b, p):
    if p['id'] not in P.C: raise Err(404, 'Unknown provider')
    h.send_json(200, P.test(p['id'], user_cfg(u['id'])))
@route('GET', '/api/providers/:id/models')
def models(h, u, b, p):
    pid = p['id']; cfg = user_cfg(u['id'])
    if pid not in P.C: raise Err(404, 'Unknown provider')
    if not P.configured(pid, cfg): raise Err(400, 'Provider not configured')
    try: h.send_json(200, {'models': P.list_models(pid, cfg), 'note': 'No discovery endpoint for this provider; type a model ID from its official catalog.' if P.C[pid].get('nodisc') else None})
    except Exception as e:
        hint = 'Ollama not reachable at %s. If installed it normally runs in the background (do not start a second server). Missing model? Run: ollama pull llama3.2' % (cfg.get('OLLAMA_BASE_URL') or 'http://localhost:11434') if pid == 'ollama' else ''
        h.send_json(502, {'error': P.redact(str(e), cfg), 'hint': hint})
# ---------------- conversations ----------------
@route('GET', '/api/conversations')
def convs(h, u, b, p): h.send_json(200, q('SELECT * FROM conversations WHERE user_id=? ORDER BY updated DESC', u['id']))
@route('POST', '/api/conversations')
def new_conv(h, u, b, p): h.send_json(200, {'id': run('INSERT INTO conversations(user_id,title,created,updated) VALUES(?,?,?,?)', u['id'], 'New chat', now(), now()), 'title': 'New chat'})
@route('PATCH', '/api/conversations/:id')
def rename(h, u, b, p):
    if not own_conv(u['id'], int(p['id'])): raise Err(404, 'Not found')
    run('UPDATE conversations SET title=? WHERE id=?', str(b.get('title') or 'Untitled')[:100], p['id']); h.send_json(200, {'ok': 1})
@route('DELETE', '/api/conversations/:id')
def del_conv(h, u, b, p):
    if not own_conv(u['id'], int(p['id'])): raise Err(404, 'Not found')
    run('DELETE FROM messages WHERE conv_id=?', p['id']); run('DELETE FROM conversations WHERE id=?', p['id']); h.send_json(200, {'ok': 1})
@route('GET', '/api/conversations/:id/messages')
def msgs(h, u, b, p):
    if not own_conv(u['id'], int(p['id'])): raise Err(404, 'Not found')
    h.send_json(200, [{**m, 'meta': json.loads(m['meta']) if m['meta'] else None} for m in q('SELECT id,role,content,meta,created FROM messages WHERE conv_id=? ORDER BY id', p['id'])])
@route('DELETE', '/api/conversations/:id/messages')
def clear(h, u, b, p):
    if not own_conv(u['id'], int(p['id'])): raise Err(404, 'Not found')
    run('DELETE FROM messages WHERE conv_id=?', p['id']); h.send_json(200, {'ok': 1})
# ---------------- tools / data ----------------
@route('POST', '/api/tool')
def tool(h, u, b, p):  # direct UI use: the human is the one confirming
    out = execute(u['id'], b.get('name'), b.get('args') or {}, confirmed=b.get('confirmed') is True); h.send_json(400 if out['status'] == 'error' else 200, out)
@route('GET', '/api/tools')
def tools(h, u, b, p): h.send_json(200, [{'name': t['name'], 'description': t['description'], 'schema': t['schema']} for t in TOOLS])
@route('GET', '/api/study_plans')
def plans(h, u, b, p): h.send_json(200, [{**r, 'plan': json.loads(r['plan'])} for r in q('SELECT id,title,plan,created FROM study_plans WHERE user_id=? ORDER BY id DESC', u['id'])])
@route('DELETE', '/api/study_plans/:id')
def del_plan(h, u, b, p): run('DELETE FROM study_plans WHERE id=? AND user_id=?', p['id'], u['id']); h.send_json(200, {'ok': 1})
@route('GET', '/api/stats')
def stats(h, u, b, p):
    """Dashboard data: task counts, 7-day completion chart, agent activity by tool, recent agent actions."""
    uid = u['id']; t = q('SELECT * FROM tasks WHERE user_id=?', uid); done = [x for x in t if x['done']]; today = datetime.date.today()
    weekly = [{'label': d.strftime('%a'), 'value': sum(1 for x in done if x['done_at'] and datetime.date.fromtimestamp(x['done_at'] / 1000) == d)} for d in (today - datetime.timedelta(days=i) for i in range(6, -1, -1))]
    by_tool, actions = {}, []
    for r in q('SELECT steps FROM agent_runs WHERE user_id=? ORDER BY id DESC LIMIT 200', uid):
        for s in json.loads(r['steps']):
            if s.get('type') == 'tool_result': by_tool[s['tool']] = by_tool.get(s['tool'], 0) + 1; actions.append({'tool': s['tool'], 'status': 'success' if s.get('status') == 'ok' else 'failed'})
    h.send_json(200, {'total': len(t), 'completed': len(done), 'pending': len(t) - len(done), 'rate': round(100 * len(done) / len(t)) if t else 0, 'weekly': weekly,
      'convs': q('SELECT id,title FROM conversations WHERE user_id=? ORDER BY updated DESC LIMIT 4', uid), 'by_tool': [{'label': k, 'value': v} for k, v in sorted(by_tool.items(), key=lambda x: -x[1])[:6]], 'actions': actions[:6]})
@route('GET', '/api/overview')
def overview(h, u, b, p):
    uid = u['id']; t = q('SELECT * FROM tasks WHERE user_id=?', uid); done = [x for x in t if x['done']]; today = datetime.date.today()
    days = [(today - datetime.timedelta(days=i)) for i in range(6, -1, -1)]
    chart = [{'label': d.strftime('%a'), 'count': sum(1 for x in done if x['done_at'] and datetime.date.fromtimestamp(x['done_at'] / 1000) == d)} for d in days]
    by_tool, recent = {}, []
    for r in q('SELECT steps,created FROM agent_runs WHERE user_id=? ORDER BY id DESC LIMIT 200', uid):
        for s in json.loads(r['steps']):
            if s.get('type') == 'tool_result': by_tool[s['tool']] = by_tool.get(s['tool'], 0) + 1; recent.append({'tool': s['tool'], 'status': 'success' if s['status'] == 'ok' else 'failed', 'at': r['created']})
    h.send_json(200, {'total': len(t), 'completed': len(done), 'pending': len(t) - len(done), 'rate': round(100 * len(done) / len(t)) if t else 0, 'chart': chart,
      'conversations': q('SELECT id,title FROM conversations WHERE user_id=? ORDER BY updated DESC LIMIT 4', uid), 'by_tool': sorted(({'tool': k, 'count': v} for k, v in by_tool.items()), key=lambda x: -x['count'])[:6],
      'recent': recent[:6], 'notes': one('SELECT COUNT(*) c FROM notes WHERE user_id=?', uid)['c'], 'plans': one('SELECT COUNT(*) c FROM study_plans WHERE user_id=?', uid)['c']})
# ---------------- chat (Server-Sent Events) ----------------
@route('POST', '/api/chat')
def chat(h, u, b, p):
    uid = u['id']
    if limited('chat%d' % uid, 30): raise Err(429, 'Rate limit: slow down')
    message = str(b.get('message') or '').strip()[:8000]
    if not message: raise Err(400, 'Empty message')
    cfg, st = user_cfg(uid), settings(uid); provider = b.get('provider') or st.get('provider') or 'builtin'; model = b.get('model'); cid = b.get('conv_id')
    if cid and not own_conv(uid, int(cid)): raise Err(404, 'Conversation not found')
    if not cid: cid = run('INSERT INTO conversations(user_id,title,created,updated) VALUES(?,?,?,?)', uid, message[:50], now(), now())
    h.send_response(200); h.send_header('Content-Type', 'text/event-stream'); h.send_header('Cache-Control', 'no-cache'); h.end_headers()
    def ev(t, **d): h.wfile.write(('data: %s\n\n' % json.dumps({'t': t, **d}, default=str)).encode()); h.wfile.flush()
    try:
        if provider == 'auto': a = pick_auto(cfg, {'models': st.get('models'), **(st.get('autoPrefs') or {})}); provider, model = a['provider'], a['model']; ev('auto', **a)  # a manual choice is never silently switched
        else:
            if provider not in P.C: raise P.ProviderError('Unknown provider')
            if not P.configured(provider, cfg): raise P.ProviderError('%s is not configured. Add its key in Settings.' % P.C[provider]['name'])
            model = model or (st.get('models') or {}).get(provider) or (cfg.get('OLLAMA_MODEL') if provider == 'ollama' else 'rule-based' if provider == 'builtin' else None)
            if not model: raise P.ProviderError('Select a model for %s first.' % P.C[provider]['name'])
        hist = list(reversed(q('SELECT role,content FROM messages WHERE conv_id=? ORDER BY id DESC LIMIT 20', cid)))
        run('INSERT INTO messages(conv_id,role,content,created) VALUES(?,?,?,?)', cid, 'user', message, now())
        r = run_agent(uid, cfg, provider, model, hist, message, lambda s: ev('step', step=s))
        meta = {'provider': provider, 'model': model, 'providerName': P.C[provider]['name'], 'steps': r['steps'], 'pending': r['pending']}
        run('INSERT INTO messages(conv_id,role,content,meta,created) VALUES(?,?,?,?,?)', cid, 'assistant', r['reply'], json.dumps(meta, default=str), now())
        run('UPDATE conversations SET updated=? WHERE id=?', now(), cid); run('INSERT INTO agent_runs(user_id,conv_id,provider,model,steps,created) VALUES(?,?,?,?,?,?)', uid, cid, provider, model, json.dumps(r['steps'], default=str), now())
        ev('done', conv_id=cid, reply=r['reply'], meta=meta)
    except (BrokenPipeError, ConnectionResetError): return
    except Exception as e:
        ev('error', conv_id=cid, error=P.redact(str(e), cfg), hint=('Make sure Ollama is running (it usually runs in the background) and the model is installed: ollama pull ' + (model or 'llama3.2')) if provider == 'ollama' else None)
    h.close_connection = True
def make_server(port=0, host='127.0.0.1'):
    class S(ThreadingHTTPServer): daemon_threads = True
    return S((host, port), H)
if __name__ == '__main__':
    port = int(os.environ.get('PORT') or 8000); srv = make_server(port)
    print('\nOmniAgent running at http://localhost:%d  (Ctrl+C to stop)\n' % port)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
