"""Centralised tool registry. Every tool: name, description, JSON schema, validation, backend function, status, error handling."""
import json, math, re, datetime
from .db import q, one, run, now
class ToolError(Exception): pass
def calc(src):
    s = re.sub(r'\s+', '', src).replace('^', '**'); st = {'i': 0}
    fn = {'sqrt': math.sqrt, 'sin': math.sin, 'cos': math.cos, 'tan': math.tan, 'log': math.log10, 'ln': math.log, 'abs': abs, 'round': round}
    def peek(t=None): return s[st['i']:st['i'] + len(t)] == t if t else (s[st['i']] if st['i'] < len(s) else '')
    def prim():
        if peek() == '(':
            st['i'] += 1; v = add()
            if peek() != ')': raise ToolError('Missing )')
            st['i'] += 1; return v
        m = re.match(r'[a-z]+', s[st['i']:])
        if m:
            w = m.group(0)
            if w == 'pi': st['i'] += 2; return math.pi
            if w not in fn: raise ToolError('Unknown function ' + w)
            st['i'] += len(w)
            if peek() != '(': raise ToolError('Expected (')
            st['i'] += 1; v = add()
            if peek() != ')': raise ToolError('Missing )')
            st['i'] += 1; return fn[w](v)
        m = re.match(r'\d+\.?\d*|\.\d+', s[st['i']:])
        if not m: raise ToolError('Unexpected token at %d' % st['i'])
        st['i'] += len(m.group(0)); return float(m.group(0))
    def un():
        if peek() == '-': st['i'] += 1; return -un()
        if peek() == '+': st['i'] += 1; return un()
        b = prim()
        if peek('**'): st['i'] += 2; return b ** un()
        return b
    def mul():
        v = un()
        while True:
            if peek() == '*' and not peek('**'): st['i'] += 1; v *= un()
            elif peek() == '/': st['i'] += 1; d = un(); v = v / d if d else (_ for _ in ()).throw(ToolError('Division by zero'))
            elif peek() == '%': st['i'] += 1; v %= un()
            else: return v
    def add():
        v = mul()
        while True:
            if peek() == '+': st['i'] += 1; v += mul()
            elif peek() == '-': st['i'] += 1; v -= mul()
            else: return v
    try:
        r = add()
        if st['i'] < len(s): raise ToolError('Unexpected input at %d' % st['i'])
        if not math.isfinite(r): raise ToolError('Result is not finite')
    except (ValueError, OverflowError, ZeroDivisionError) as e: raise ToolError(str(e))
    return int(r) if r == int(r) and abs(r) < 1e15 else r
def study_plan(a):
    hours = a['hours']; W = {'easy': 1, 'medium': 1.5, 'hard': 2}
    subs = [({'name': x, 'difficulty': 'medium'} if isinstance(x, str) else {'name': x['name'], 'difficulty': x.get('difficulty', 'medium'), 'chapters': x.get('chapters')}) for x in a['subjects']]
    total = hours * 60; block, brk = 50, 10; nb = max(1, int(total // (block + brk))); study = total - (nb - 1) * brk
    ws = sum(W.get(s['difficulty'], 1.5) for s in subs)
    for s in subs: s['minutes'] = round(study * W.get(s['difficulty'], 1.5) / ws)
    subs[0]['minutes'] += round(study) - sum(s['minutes'] for s in subs)
    queue = sorted(subs, key=lambda s: -W.get(s['difficulty'], 1.5))  # hardest first while fresh
    t = (lambda h, m: int(h) * 60 + int(m))(*a['start_time'].split(':')) if a.get('start_time') else 540
    f = lambda m: '%02d:%02d' % ((m // 60) % 24, m % 60); sched = []
    for idx, s in enumerate(queue):
        left = s['minutes']
        while left > 0:
            d = min(left, block); sched.append({'start': f(t), 'end': f(t + d), 'type': 'study', 'subject': s['name'], 'chapters': s.get('chapters')}); t += d; left -= d
            if left > 0 or idx < len(queue) - 1: sched.append({'start': f(t), 'end': f(t + brk), 'type': 'break'}); t += brk
    if sched and sched[-1]['type'] == 'break': sched.pop()
    return {'total_hours': hours, 'exam_date': a.get('exam_date'), 'allocation': [{'subject': s['name'], 'difficulty': s['difficulty'], 'minutes': s['minutes']} for s in subs], 'schedule': sched}
def _own(table, u, i): return one('SELECT * FROM %s WHERE id=? AND user_id=?' % table, i, u)
def _need(a, *ks):
    for k in ks:
        if not a.get(k): raise ToolError('%s required' % k)
def t_calc(u, a): return {'expression': a['expression'], 'result': calc(a['expression'])}
def t_study(u, a):
    if not 0 < a['hours'] <= 16: raise ToolError('hours must be between 0 and 16')
    if not a['subjects']: raise ToolError('at least one subject required')
    p = study_plan(a); i = run('INSERT INTO study_plans(user_id,title,plan,created) VALUES(?,?,?,?)', u, a.get('title') or 'Study plan ' + datetime.date.today().isoformat(), json.dumps(p), now()); return {'id': i, **p}
def t_tasks(u, a):
    act = a['action']
    if act == 'add': _need(a, 'title'); return {'id': run('INSERT INTO tasks(user_id,title,category,priority,deadline,created) VALUES(?,?,?,?,?,?)', u, a['title'], a.get('category') or 'general', a.get('priority') or 'medium', a.get('deadline'), now())}
    if act == 'list':
        sql, p = 'SELECT * FROM tasks WHERE user_id=?', [u]
        if a.get('filter') == 'pending': sql += ' AND done=0'
        if a.get('filter') == 'done': sql += ' AND done=1'
        if a.get('search'): sql += ' AND title LIKE ?'; p.append('%' + a['search'] + '%')
        t = q(sql + ' ORDER BY done,deadline IS NULL,deadline', *p); return {'tasks': t, 'pending': sum(1 for x in t if not x['done']), 'completed': sum(1 for x in t if x['done'])}
    if not _own('tasks', u, a.get('id')): raise ToolError('Task not found')
    if act == 'update':
        for k in ('title', 'category', 'priority', 'deadline'):
            if a.get(k) is not None: run('UPDATE tasks SET %s=? WHERE id=? AND user_id=?' % k, a[k], a['id'], u)
        return {'updated': a['id']}
    if act == 'complete': run('UPDATE tasks SET done=1,done_at=? WHERE id=? AND user_id=?', now(), a['id'], u); return {'completed': a['id']}
    if act == 'delete': run('DELETE FROM tasks WHERE id=? AND user_id=?', a['id'], u); return {'deleted': a['id']}
def t_notes(u, a):
    act = a['action']
    if act == 'add': _need(a, 'title'); return {'id': run('INSERT INTO notes(user_id,title,body,folder,tags,created,updated) VALUES(?,?,?,?,?,?,?)', u, a['title'], a.get('body', ''), a.get('folder') or 'General', ','.join(a.get('tags') or []), now(), now())}
    if act == 'list': return {'notes': q('SELECT * FROM notes WHERE user_id=? ORDER BY pinned DESC,updated DESC', u)}
    if act == 'search': k = '%' + (a.get('query') or '') + '%'; return {'notes': q('SELECT * FROM notes WHERE user_id=? AND (title LIKE ? OR body LIKE ? OR tags LIKE ?) ORDER BY pinned DESC', u, k, k, k)}
    if not _own('notes', u, a.get('id')): raise ToolError('Note not found')
    if act == 'update':
        for k in ('title', 'body', 'folder'):
            if a.get(k) is not None: run('UPDATE notes SET %s=?,updated=? WHERE id=? AND user_id=?' % k, a[k], now(), a['id'], u)
        if a.get('tags') is not None: run('UPDATE notes SET tags=? WHERE id=? AND user_id=?', ','.join(a['tags']), a['id'], u)
        return {'updated': a['id']}
    if act == 'pin': run('UPDATE notes SET pinned=1-pinned WHERE id=? AND user_id=?', a['id'], u); return {'toggled': a['id']}
    if act == 'delete': run('DELETE FROM notes WHERE id=? AND user_id=?', a['id'], u); return {'deleted': a['id']}
def t_goals(u, a):
    if a['action'] == 'list': return {'goals': [{**g, 'steps': json.loads(g['steps'])} for g in q('SELECT * FROM goals WHERE user_id=?', u)]}
    _need(a, 'title'); return {'id': run('INSERT INTO goals(user_id,title,steps,created) VALUES(?,?,?,?)', u, a['title'], json.dumps(a.get('steps') or []), now())}
def t_remind(u, a):
    act = a['action']
    if act == 'add': _need(a, 'text'); return {'id': run('INSERT INTO reminders(user_id,text,due) VALUES(?,?,?)', u, a['text'], a.get('due'))}
    if act == 'complete':
        if not _own('reminders', u, a.get('id')): raise ToolError('Reminder not found')
        run('UPDATE reminders SET done=1 WHERE id=? AND user_id=?', a['id'], u); return {'completed': a['id']}
    return {'reminders': q('SELECT * FROM reminders WHERE user_id=? ORDER BY done,due', u)}
def t_decide(u, a): return {'ranking': sorted([{'option': o['name'], 'total': round(sum(w * o['scores'].get(c, 0) for c, w in a['criteria'].items()), 2)} for o in a['options']], key=lambda x: -x['total'])}
def t_prod(u, a):
    t = q('SELECT * FROM tasks WHERE user_id=?', u); d = sum(1 for x in t if x['done']); today = datetime.date.today().isoformat()
    return {'total': len(t), 'completed': d, 'pending': len(t) - d, 'overdue': [x['title'] for x in t if not x['done'] and x['deadline'] and x['deadline'] < today], 'completion_rate_pct': round(100 * d / len(t), 1) if t else 0}
def t_data(u, a):
    v = sorted(a['values'])
    if not v: raise ToolError('values empty')
    n = len(v); m = sum(v) / n
    return {'count': n, 'min': v[0], 'max': v[-1], 'mean': m, 'median': v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2, 'std_dev': math.sqrt(sum((x - m) ** 2 for x in v) / n)}
S = lambda **p: {'type': 'object', 'properties': p}
def _s(props, req=()): return {'type': 'object', 'properties': props, 'required': list(req)}
str_, num, arr = {'type': 'string'}, {'type': 'number'}, {'type': 'array'}
TOOLS = [
 dict(name='calculator', description='Evaluate a math expression exactly. Supports + - * / % ^ parentheses sqrt sin cos tan log ln abs round pi.', schema=_s({'expression': str_}, ['expression']), run=t_calc),
 dict(name='study_planner', description='Generate and save a realistic study schedule across subjects for given available hours. Harder subjects get more time and go first; 10-min breaks between 50-min blocks.', schema=_s({'subjects': {'type': 'array', 'items': {'type': 'object', 'properties': {'name': str_, 'difficulty': {'type': 'string', 'enum': ['easy', 'medium', 'hard']}, 'chapters': arr}, 'required': ['name']}}, 'hours': num, 'start_time': str_, 'exam_date': str_, 'title': str_}, ['subjects', 'hours']), run=t_study),
 dict(name='task_manager', description="Manage the user's tasks. action: add, list, update, complete, delete (delete needs user confirmation).", schema=_s({'action': {'type': 'string', 'enum': ['add', 'list', 'update', 'complete', 'delete']}, 'id': num, 'title': str_, 'category': str_, 'priority': {'type': 'string', 'enum': ['low', 'medium', 'high']}, 'deadline': str_, 'filter': {'type': 'string', 'enum': ['all', 'pending', 'done']}, 'search': str_}, ['action']), run=t_tasks, destructive=lambda a: a.get('action') == 'delete'),
 dict(name='notes_manager', description='Manage notes. action: add, list, search, update, pin, delete (delete needs user confirmation).', schema=_s({'action': {'type': 'string', 'enum': ['add', 'list', 'search', 'update', 'pin', 'delete']}, 'id': num, 'title': str_, 'body': str_, 'folder': str_, 'tags': arr, 'query': str_}, ['action']), run=t_notes, destructive=lambda a: a.get('action') == 'delete'),
 dict(name='goal_planner', description='Create or list goals with milestone steps.', schema=_s({'action': {'type': 'string', 'enum': ['add', 'list']}, 'title': str_, 'steps': arr}, ['action']), run=t_goals),
 dict(name='reminder_manager', description='Add, list or complete reminders (stored in the app).', schema=_s({'action': {'type': 'string', 'enum': ['add', 'list', 'complete']}, 'text': str_, 'due': str_, 'id': num}, ['action']), run=t_remind),
 dict(name='decision_assistant', description='Weighted decision matrix: score options against weighted criteria and rank them.', schema=_s({'options': arr, 'criteria': {'type': 'object'}}, ['options', 'criteria']), run=t_decide),
 dict(name='productivity_analyzer', description="Compute the user's task completion stats and overdue tasks from stored data.", schema=_s({}), run=t_prod),
 dict(name='data_analysis', description='Descriptive statistics for a list of numbers.', schema=_s({'values': arr}, ['values']), run=t_data),
]
_PY = {'string': str, 'number': (int, float), 'array': list, 'object': dict}
def validate(schema, a):
    if not isinstance(a, dict): raise ToolError('Arguments must be an object')
    for r in schema.get('required', []):
        if a.get(r) is None: raise ToolError('Missing required argument: ' + r)
    for k, s in schema.get('properties', {}).items():
        if a.get(k) is None: continue
        t = s.get('type')
        if t in _PY and (not isinstance(a[k], _PY[t]) or isinstance(a[k], bool)): raise ToolError('Argument %s must be %s' % (k, t))
        if s.get('enum') and a[k] not in s['enum']: raise ToolError('Argument %s must be one of %s' % (k, ', '.join(s['enum'])))
def execute(user_id, name, args, confirmed=False):
    t = next((x for x in TOOLS if x['name'] == name), None)
    if not t: return {'status': 'error', 'error': 'Unknown tool ' + str(name)}
    try:
        args = args or {}; validate(t['schema'], args)
        if t.get('destructive') and t['destructive'](args) and not confirmed: return {'status': 'needs_confirmation', 'tool': name, 'args': args}
        return {'status': 'ok', 'result': t['run'](user_id, args)}
    except ToolError as e: return {'status': 'error', 'error': str(e)}
    except Exception as e: return {'status': 'error', 'error': 'Tool failed: %s' % e}
