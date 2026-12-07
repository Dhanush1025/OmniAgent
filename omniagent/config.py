"""Loads .env (local secrets) into os.environ; auto-generates SESSION_SECRET_KEY."""
import os, secrets, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = os.path.join(ROOT, '.env')

def load():
    if not os.path.exists(ENV):
        ex = os.path.join(ROOT, '.env.example')
        open(ENV, 'w').write(open(ex).read() if os.path.exists(ex) else '')
    for line in open(ENV, encoding='utf-8').read().splitlines():
        m = re.match(r'^\s*([A-Z0-9_]+)\s*=\s*([^#]*?)\s*(#.*)?$', line)
        if m and not os.environ.get(m.group(1)):
            os.environ[m.group(1)] = m.group(2)
    if not os.environ.get('SESSION_SECRET_KEY'):
        k = secrets.token_hex(32); os.environ['SESSION_SECRET_KEY'] = k
        t = open(ENV, encoding='utf-8').read()
        t = re.sub(r'^SESSION_SECRET_KEY=.*$', 'SESSION_SECRET_KEY=' + k, t, flags=re.M) if re.search(r'^SESSION_SECRET_KEY=', t, re.M) else t + '\nSESSION_SECRET_KEY=' + k + '\n'
        open(ENV, 'w', encoding='utf-8').write(t)
