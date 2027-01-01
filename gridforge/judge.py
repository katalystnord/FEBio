"""judge.py OUT: the answers of a run against all three of FEBio's own records."""
import sys, json, importlib.util, os
base = os.path.join(os.path.abspath(os.environ.get('FEBIO_TESTSUITE', 'TestSuite')), 'code', '')
def gold(w):
    s = importlib.util.spec_from_file_location(w, base + w + 'GoldStandards.py'); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m.stdResults
G = {w: gold(w) for w in ('linux', 'macOS', 'windows')}
R = json.load(open(sys.argv[1] + '/results.json')); 
def f(x):
    try: return float(x or 0)
    except ValueError: return 0.0 if x == '=' else float('nan')
def val(w, n):
    v = G[w].get(n); return None if v is None or v[0] != 'Normal' else f(v[1] if n.startswith('op') else v[6])
count = {}
for n, r in sorted(R.items()):
    vs = [v for v in (val(w, n) for w in G) if v is not None]
    if r['state'] != 'Normal': k = r['state'] + (' (recorded too)' if G['linux'].get(n, [0])[0] == r['state'] else '')
    elif not vs: k = 'no record'
    else:
        try: x = f(r.get('value'))
        except ValueError: x = float('nan')
        size = max(map(abs, vs)) or 1e-30; off = min(abs(x - v) for v in vs) / size; spread = (max(vs) - min(vs)) / size
        r.update(offmin=off, spread=spread)
        k = 'agrees to 1e-6' if off < 1e-6 or abs(x) < 1e-9 and size < 1e-9 else 'agrees to 1e-3' if off < 1e-3 else 'within twice the records\' own spread' if off <= 2 * spread else 'OFF'
    count.setdefault(k, []).append(n)
for k, v in sorted(count.items()): print(len(v), k)
for k, v in count.items():
    if not k.startswith('agrees') and k != 'no record':
        for n in v:
            r = R[n]; print(f"  {k:14.14} {n:6} {r['s']:6.1f}s got {r.get('steps')}/{r.get('its')}/{r.get('value')} linux {G['linux'].get(n, '-')[:3]}", [G[w].get(n, [None])[-1] for w in G], repr(r['err'].strip()[-90:]))
