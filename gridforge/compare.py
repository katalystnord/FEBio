"""Runs FEBio's own test problems and holds the results to the recorded ones.
compare.py FEBIO OUT [-j N] [-t SECONDS] [regex ...]
FEBIO_TESTSUITE: a clone of github.com/febiosoftware/TestSuite (default ./TestSuite)."""
import sys, os, re, glob, time, subprocess, json, importlib.util
from concurrent.futures import ThreadPoolExecutor
a = sys.argv[1:]; febio, out = map(os.path.abspath, a[:2]); jobs, limit, exps = 8, 60, []
i = 2
while i < len(a):
    if a[i] == '-j': jobs = int(a[i+1]); i += 2
    elif a[i] == '-t': limit = float(a[i+1]); i += 2
    else: exps.append(a[i]); i += 1
suite = os.path.abspath(os.environ.get('FEBIO_TESTSUITE', 'TestSuite'))
spec = importlib.util.spec_from_file_location('gold', suite + '/code/linuxGoldStandards.py')
g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g); gold = g.stdResults
os.makedirs(out, exist_ok=True)
verify = suite + '/Verify'
names = [n for n in sorted(os.path.basename(f)[:-4] for f in glob.glob(verify + '/*.feb'))
         if not n.startswith('oi') and (not exps or any(re.search(e, n) for e in exps))]
def run(n):
    log = f'{out}/{n}.log'
    cmd = [febio, '-i', f'{verify}/{n}.feb', '-o', log, '-p', f'{out}/{n}.xplt', '-silent']
    if n.startswith('op'): cmd = [febio, '-i', f'{verify}/oi{n[2:]}.feb', '-s', f'{verify}/{n}.feb', '-o', log, '-p', f'{out}/{n}.xplt', '-silent']
    else: cmd.insert(5, '-task=test')
    t = time.time()
    try:
        p = subprocess.run(cmd, cwd=verify, env={'OMP_NUM_THREADS': '1', 'OPENBLAS_NUM_THREADS': '1', 'LD_LIBRARY_PATH': os.environ.get('LD_LIBRARY_PATH', '')}, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=limit)
        state, err = ('Normal' if p.returncode == 0 else 'Error'), p.stderr.decode(errors='replace')[-300:]
    except subprocess.TimeoutExpired: state, err = 'Slow', ''
    r = {'state': state, 'err': err, 's': round(time.time() - t, 2), 'rc': None if state == 'Slow' else p.returncode}
    text = open(log, errors='replace').read() if os.path.exists(log) else ''
    if n.startswith('op'):
        for l in text.splitlines():
            if 'Final objective value' in l: r['value'] = l.split()[5]
            if 'Total iterations' in l: r['its'] = int(l[43:])
    else:
        for key, word in (('steps', 'time steps completed'), ('its', 'Total number of equilibrium'), ('rhs', 'Total number of right hand'), ('ref', 'Total number of stiffness ref')):
            m = re.findall(r'.*%s.*?:\s*(\d+)' % word, text)
            if m: r[key] = int(m[-1])
        m = text.rfind('Data Record #1')
        if m >= 0:
            ls = text[m:].splitlines()
            if len(ls) > 5 and len(ls[5].split(' ')) > 1: r['value'] = ls[5].split(' ')[1]
    try: os.remove(f'{out}/{n}.xplt')
    except OSError: pass
    w = gold.get(n)
    if w is None: r['verdict'] = 'no record'
    elif state != w[0]: r['verdict'] = 'state'
    elif state != 'Normal': r['verdict'] = 'same'
    else:
        want = w[1] if n.startswith('op') else w[6]
        try: x, y = float(r.get('value') or 0), float(want or 0); r['off'] = abs(x - y) / max(abs(y), 1e-30) if x != y else 0
        except ValueError: r['off'] = 0 if str(r.get('value')) == str(want) else 1
        same = r.get('its') == (w[2]) and (n.startswith('op') or r.get('steps') == w[1])
        r['verdict'] = ('same' if same else 'path') if r['off'] < 1e-6 else 'near' if r['off'] < 1e-3 else 'off'
        r['want'] = w
    return n, r
t0 = time.time()
with ThreadPoolExecutor(jobs) as ex: res = dict(ex.map(run, names))
json.dump(res, open(out + '/results.json', 'w'), indent=1)
count = {}
for n, r in res.items(): count.setdefault(r['verdict'], []).append(n)
print(len(names), 'problems in', round(time.time() - t0), 's', {k: len(v) for k, v in count.items()})
for k in ('state', 'off', 'near', 'path'):
    for n in count.get(k, []):
        r = res[n]; print(f"  {k:5} {n}: {r['state']} {r['s']}s off {r.get('off', '-')} got {r.get('steps')}/{r.get('its')}/{r.get('value')} want {gold[n][:3]} {gold[n][-1] if len(gold[n]) > 4 else ''} {r['err'].strip()[-120:]!r}")
