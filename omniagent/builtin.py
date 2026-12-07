"""Built-in rule-based agent: works with NO API key and NO model. It does intent detection -> picks a registered tool ->
reads the real tool result -> writes the reply. It is the same loop interface as a cloud LLM, but the 'brain' is regex rules,
so it understands a fixed set of phrasings. Useful offline and for demos/viva."""
import re, json
NUM = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8}
HARD = ('math', 'physics', 'chem', 'calculus', 'algorithm', 'data structure'); EASY = ('english', 'language', 'history', 'drawing')
def _call(n, a): return {'content': '', 'tool_calls': [{'id': 'b1', 'name': n, 'args': a}]}
def _txt(t): return {'content': t, 'tool_calls': []}
def respond(messages):
    last = messages[-1]
    if last['role'] == 'tool': return _txt(_format(json.loads(last['content']), messages))
    msg = next(m['content'] for m in reversed(messages) if m['role'] == 'user'); low = msg.lower().strip()
    m = re.search(r'(\d+(?:\.\d+)?)\s*%\s*of\s*(\d+(?:\.\d+)?)', low)
    if m: return _call('calculator', {'expression': '%s/100*%s' % m.groups()})
    if 'study' in low and ('plan' in low or 'schedule' in low or 'timetable' in low):
        h = re.search(r'(\d+(?:\.\d+)?|%s)\s*(?:hours?|hrs?|h)\b' % '|'.join(NUM), low); hours = float(NUM.get(h.group(1), h.group(1))) if h else 4.0
        s = re.search(r'(?:for|on)\s+(.+?)(?:\s+(?:with|in|within|for|using|having|and\s+\d)\s+(?:\d|%s|a\s|an\s|the\s)|\s+(?:with|in)\s|$)' % '|'.join(NUM), low)
        names = [x.strip(' .') for x in re.split(r',|\band\b|&', s.group(1) if s else '') if x.strip(' .')] or ['Subject 1']
        names = [re.sub(r'^(my|the)\s+', '', n) for n in names if not re.fullmatch(r'\d.*', n)] or ['Subject 1']
        return _call('study_planner', {'subjects': [{'name': n.title(), 'difficulty': 'hard' if any(k in n for k in HARD) else 'easy' if any(k in n for k in EASY) else 'medium'} for n in names], 'hours': hours})
    m = re.search(r'add\s+(?:a\s+|an\s+)?(?:(high|medium|low)[\s-]*priority\s+)?task(?:\s+to)?\s*[:\-]?\s*(.+)', msg, re.I)
    if m:
        title = re.sub(r'\s+by\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday|tomorrow)\b.*$', '', m.group(2), flags=re.I).strip(' .'); return _call('task_manager', {'action': 'add', 'title': title[:1].upper() + title[1:], 'priority': (m.group(1) or 'medium').lower()})
    if re.search(r'(show|list|what).*(tasks|to-?do)', low) or low in ('tasks', 'my tasks'): return _call('task_manager', {'action': 'list', 'filter': 'pending' if 'pending' in low else 'all'})
    if re.search(r'productiv|analy[sz]e my|overdue|completion', low): return _call('productivity_analyzer', {})
    m = re.search(r'(?:create|add|write|make)\s+(?:a\s+)?note\s*(?:titled|called|about|:)?\s*"?(.+?)"?(?:\s+with\s+(.+))?$', msg, re.I)
    if m: return _call('notes_manager', {'action': 'add', 'title': m.group(1).strip(' .:')[:80], 'body': m.group(2) or ''})
    if re.search(r'\bgoals?\b', low) and re.search(r'show|list|my goals', low): return _call('goal_planner', {'action': 'list'})
    expr = re.sub(r'^(?:what\s+is|what\'s|calculate|calc|compute|evaluate|solve)\s*', '', low).rstrip('?= .')
    if re.fullmatch(r'[\d\s+\-*/^%().a-z]+', expr) and re.search(r'\d', expr) and re.search(r'[+\-*/^%]|sqrt|sin|cos|log|pi', expr): return _call('calculator', {'expression': expr})
    return _txt("I'm the built-in rule-based agent (no AI model). I can: calculate (e.g. `15% of 2480`, `(12+8)*3/4`), make a study plan (`study plan for Maths, Physics and English with four hours`), add or list tasks, create notes, show goals, and analyse productivity. For free-form questions pick Ollama or a cloud provider in the model selector.")
def _format(out, messages):
    if out.get('status') == 'error': return 'The tool reported an error: %s. Please rephrase and try again.' % out.get('error')
    if out.get('status') == 'held': return 'That action needs your confirmation. Press the confirm button below the message to proceed.'
    r = out.get('result', {})
    if 'schedule' in r:
        a = ', '.join('%s %d min' % (x['subject'], x['minutes']) for x in r['allocation']); n = sum(1 for b in r['schedule'] if b['type'] == 'study')
        return 'Your **%gh study plan** is saved (%d study blocks with 10-minute breaks). Harder subjects come first while you are fresh. Allocation: %s.\n\nOpen the Study planner page to see the timetable.' % (r['total_hours'], n, a)
    if 'expression' in r: return 'The answer is **%s**.' % (('%.10g' % r['result']) if isinstance(r['result'], float) else r['result'])
    if 'tasks' in r:
        if not r['tasks']: return 'You have no tasks yet.'
        return '%d pending, %d completed:\n' % (r['pending'], r['completed']) + '\n'.join('%s %s (%s%s)' % ('✔' if t['done'] else '•', t['title'], t['priority'], ', due ' + t['deadline'] if t['deadline'] else '') for t in r['tasks'])
    if 'completion_rate_pct' in r: return 'You have completed **%s of %s** tasks (%s%%). %s' % (r['completed'], r['total'], r['completion_rate_pct'], ('Overdue: ' + ', '.join(r['overdue'])) if r['overdue'] else 'Nothing is overdue.')
    if 'goals' in r: return '\n'.join('• %s: %s' % (g['title'], ', '.join(g['steps'])) for g in r['goals']) or 'No goals yet.'
    if 'id' in r: return 'Done. Saved with id %s.' % r['id']
    return 'Done.'
