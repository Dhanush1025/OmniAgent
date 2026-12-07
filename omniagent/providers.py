"""Provider adapters (urllib only). One OpenAI-compatible adapter covers most providers; Anthropic has a native adapter.
Endpoints are from vendor docs as known at build time - verify with Settings > Test connection."""
import json, urllib.request, urllib.error, urllib.parse
C = {
 'gemini': dict(name='Google Gemini', keys=['GEMINI_API_KEY'], base=lambda c: 'https://generativelanguage.googleapis.com/v1beta/openai'),
 'groq': dict(name='Groq', keys=['GROQ_API_KEY'], base=lambda c: 'https://api.groq.com/openai/v1'),
 'openrouter': dict(name='OpenRouter', keys=['OPENROUTER_API_KEY'], base=lambda c: 'https://openrouter.ai/api/v1'),
 'nvidia': dict(name='NVIDIA NIM', keys=['NVIDIA_NIM_API_KEY'], base=lambda c: 'https://integrate.api.nvidia.com/v1'),
 'cloudflare': dict(name='Cloudflare Workers AI', keys=['CLOUDFLARE_API_TOKEN', 'CLOUDFLARE_ACCOUNT_ID'], base=lambda c: 'https://api.cloudflare.com/client/v4/accounts/%s/ai/v1' % urllib.parse.quote(c.get('CLOUDFLARE_ACCOUNT_ID', '')), nodisc=True),
 'mistral': dict(name='Mistral AI', keys=['MISTRAL_API_KEY'], base=lambda c: 'https://api.mistral.ai/v1'),
 'openai': dict(name='OpenAI (ChatGPT)', keys=['OPENAI_API_KEY'], base=lambda c: 'https://api.openai.com/v1'),
 'anthropic': dict(name='Anthropic Claude', keys=['ANTHROPIC_API_KEY']),
 'xai': dict(name='xAI Grok', keys=['XAI_API_KEY'], base=lambda c: 'https://api.x.ai/v1'),
 'deepseek': dict(name='DeepSeek', keys=['DEEPSEEK_API_KEY'], base=lambda c: 'https://api.deepseek.com/v1'),
 'ollama': dict(name='Ollama (on your PC)', keys=[], local=True),
 'builtin': dict(name='Built-in agent', keys=[], local=True),
}
ALL_KEYS = sorted({k for p in C.values() for k in p['keys']})
class ProviderError(Exception):
    def __init__(self, msg, status=None): super().__init__(msg); self.status = status
def http(url, method='GET', headers=None, body=None, timeout=60):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r: return json.loads(r.read().decode() or '{}')
    except urllib.error.HTTPError as e:
        t = e.read().decode(errors='replace')
        try: j = json.loads(t); m = (j.get('error') or {}); m = m.get('message') if isinstance(m, dict) else (m or j.get('message'))
        except Exception: m = t
        raise ProviderError('HTTP %s: %s' % (e.code, str(m)[:200]), e.code)
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise ProviderError('Timed out' if 'timed out' in str(e) else 'Network error: %s' % getattr(e, 'reason', e))
def configured(pid, cfg): return True if C[pid].get('local') else all(cfg.get(k) for k in C[pid]['keys'])
def _auth(pid, cfg):
    h = {'Content-Type': 'application/json'}; k = C[pid]['keys']
    if k and cfg.get(k[0]): h['Authorization'] = 'Bearer ' + cfg[k[0]]
    return h
def _anth(cfg): return {'x-api-key': cfg.get('ANTHROPIC_API_KEY', ''), 'anthropic-version': '2023-06-01', 'Content-Type': 'application/json'}
def ollama_base(cfg): return (cfg.get('OLLAMA_BASE_URL') or 'http://localhost:11434').rstrip('/')
def list_models(pid, cfg):
    if pid == 'builtin': return [{'id': 'rule-based', 'caps': ['offline', 'tools']}]
    if pid == 'ollama': return [{'id': m['name'], 'caps': ['text', 'tools (model-dependent)']} for m in http(ollama_base(cfg) + '/api/tags', timeout=8)['models']]
    if pid == 'anthropic': return [{'id': m['id'], 'caps': ['text', 'tools', 'vision']} for m in http('https://api.anthropic.com/v1/models?limit=100', headers=_anth(cfg), timeout=15)['data']]
    if C[pid].get('nodisc'): return []
    j = http(C[pid]['base'](cfg) + '/models', headers=_auth(pid, cfg), timeout=15)
    return [{'id': (m.get('id') or m.get('name', '')).replace('models/', ''), 'caps': ['text']} for m in (j.get('data') or j.get('models') or [])]
def _to_anthropic(messages):
    sys = '\n'.join(m['content'] for m in messages if m['role'] == 'system'); out = []
    for m in messages:
        if m['role'] == 'system': continue
        if m['role'] == 'assistant' and m.get('tool_calls'):
            c = ([{'type': 'text', 'text': m['content']}] if m.get('content') else []) + [{'type': 'tool_use', 'id': t['id'], 'name': t['name'], 'input': t['args']} for t in m['tool_calls']]
            out.append({'role': 'assistant', 'content': c})
        elif m['role'] == 'tool':
            b = {'type': 'tool_result', 'tool_use_id': m['tool_call_id'], 'content': m['content']}
            if out and out[-1]['role'] == 'user' and isinstance(out[-1]['content'], list): out[-1]['content'].append(b)
            else: out.append({'role': 'user', 'content': [b]})
        else: out.append({'role': m['role'], 'content': m['content']})
    return sys, out
def chat(pid, cfg, model, messages, tools):
    """Returns {'content': str, 'tool_calls': [{'id','name','args'}]}. messages use OpenAI shape; assistant tool calls in m['tool_calls']."""
    if pid == 'builtin':
        from .builtin import respond; return respond(messages)
    if not model: raise ProviderError('No model selected for ' + C[pid]['name'])
    if pid == 'anthropic':
        sys, out = _to_anthropic(messages)
        j = http('https://api.anthropic.com/v1/messages', 'POST', _anth(cfg), {'model': model, 'max_tokens': 2048, 'system': sys, 'messages': out, 'tools': [{'name': t['name'], 'description': t['description'], 'input_schema': t['schema']} for t in tools]})
        return {'content': ''.join(b['text'] for b in j['content'] if b['type'] == 'text'), 'tool_calls': [{'id': b['id'], 'name': b['name'], 'args': b['input']} for b in j['content'] if b['type'] == 'tool_use']}
    base = ollama_base(cfg) + '/v1' if pid == 'ollama' else C[pid]['base'](cfg)
    wire = [({'role': 'assistant', 'content': m.get('content') or None, 'tool_calls': [{'id': t['id'], 'type': 'function', 'function': {'name': t['name'], 'arguments': json.dumps(t['args'])}} for t in m['tool_calls']]} if m.get('tool_calls') else m) for m in messages]
    j = http(base + '/chat/completions', 'POST', _auth(pid, cfg), {'model': model, 'messages': wire, 'tools': [{'type': 'function', 'function': {'name': t['name'], 'description': t['description'], 'parameters': t['schema']}} for t in tools]}, 180 if pid == 'ollama' else 60)
    m = (j.get('choices') or [{}])[0].get('message')
    if not m: raise ProviderError('Provider returned no message')
    calls = []
    for t in m.get('tool_calls') or []:
        try: a = json.loads(t['function'].get('arguments') or '{}')
        except Exception: a = {}
        if isinstance(a, str): a = {}
        calls.append({'id': t.get('id') or 'call_%d' % len(calls), 'name': t['function']['name'], 'args': a})
    return {'content': m.get('content') or '', 'tool_calls': calls}
def test(pid, cfg):
    if not configured(pid, cfg): return {'ok': False, 'error': 'Not configured'}
    try: return {'ok': True, 'models': len(list_models(pid, cfg))}
    except Exception as e: return {'ok': False, 'error': redact(str(e), cfg)}
def redact(s, cfg):
    for v in cfg.values():
        if v and len(v) > 6: s = s.replace(v, '***')
    return s
