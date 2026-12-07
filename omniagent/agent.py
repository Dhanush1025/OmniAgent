"""Agent engine: perceive -> reason (LLM or built-in) -> validated tool call -> observe real result -> verify -> answer.
Max steps, timeout (per provider call), 1 retry on 429/5xx, destructive actions held for human confirmation."""
import json, time, datetime
from . import providers as P
from .tools import TOOLS, execute
MAX_STEPS = 6
def system_prompt(): return ("You are OmniAgent, an autonomous assistant with real tools for tasks, notes, study plans, goals, reminders, calculations and analysis. Today is %s.\n"
 "Process: understand the request, decide whether a tool is needed, call it with valid arguments, read the real result, verify it satisfies the request, then answer. Never claim a tool ran unless you received its result. "
 "If a tool returns an error, fix the arguments and retry once, otherwise report the error honestly. Destructive actions (deletes) are held for user confirmation - tell the user to confirm. Prefer one correct tool call over repeated ones.") % datetime.date.today().isoformat()
def run_agent(user_id, cfg, provider, model, history, message, on_step=lambda s: None):
    steps, pending = [], []
    def log(s): steps.append(s); on_step(s)
    log({'type': 'understanding', 'text': 'Analysing request'})
    messages = [{'role': 'system', 'content': system_prompt()}] + history + [{'role': 'user', 'content': message}]
    for i in range(MAX_STEPS):
        log({'type': 'planning', 'text': 'Reasoning (step %d/%d)' % (i + 1, MAX_STEPS)})
        tries = 0
        while True:
            try: r = P.chat(provider, cfg, model, messages, TOOLS); break
            except P.ProviderError as e:
                if tries < 1 and (e.status is None or e.status >= 500 or e.status == 429): tries += 1; time.sleep(1.5); continue
                raise P.ProviderError(P.redact(str(e), cfg), e.status)
        if not r['tool_calls']: log({'type': 'completed', 'text': 'Answer generated'}); return {'reply': r['content'], 'steps': steps, 'pending': pending}
        messages.append({'role': 'assistant', 'content': r['content'], 'tool_calls': r['tool_calls']})
        for c in r['tool_calls']:
            log({'type': 'tool_selected', 'tool': c['name'], 'args': c['args']})
            out = execute(user_id, c['name'], c['args'])  # confirmed is never True here: the agent cannot approve destructive actions
            if out['status'] == 'needs_confirmation': pending.append({'tool': c['name'], 'args': c['args']}); log({'type': 'awaiting_confirmation', 'tool': c['name']}); content = {'status': 'held', 'note': 'Awaiting user confirmation in the UI. Do not retry.'}
            else: log({'type': 'tool_result', 'tool': c['name'], 'status': out['status'], 'result': out.get('result'), 'error': out.get('error')}); content = out
            messages.append({'role': 'tool', 'tool_call_id': c['id'], 'content': json.dumps(content, default=str)})
        log({'type': 'verifying', 'text': 'Checking tool results'})
    log({'type': 'limit', 'text': 'Maximum steps reached'})
    return {'reply': 'I reached the maximum number of steps before finishing. Partial results are in the activity log.', 'steps': steps, 'pending': pending}
def pick_auto(cfg, prefs):
    """Auto mode: first configured + reachable provider (cloud/local first, built-in agent last). Reports which one was used."""
    order = [p for p in prefs.get('order', list(P.C)) if p not in prefs.get('disabled', []) and p != 'builtin'] + ['builtin']
    for pid in order:
        if not P.configured(pid, cfg): continue
        if not P.test(pid, cfg)['ok']: continue
        model = (prefs.get('models') or {}).get(pid) or (cfg.get('OLLAMA_MODEL') if pid == 'ollama' else None)
        if not model:
            try: model = (P.list_models(pid, cfg) or [{}])[0].get('id')
            except Exception: model = None
        if model: return {'provider': pid, 'model': model}
    raise P.ProviderError('Auto mode: no configured, reachable provider. Configure one in Settings.')
