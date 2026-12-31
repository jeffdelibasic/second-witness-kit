"""Puts the bird counts and the measured figures into index.html.  python3 build_page.py"""
import csv, html, os, re, subprocess, sys
os.chdir(os.path.dirname(os.path.abspath(__file__))); assert not os.path.exists('example/witness-log.jsonl'), 'move example/witness-log.jsonl away first'; rows = list(csv.DictReader(open('example/birds.csv'))); t = open('page.tpl.html', encoding='utf8').read(); f = {}
for x in 'ab':
    o = subprocess.run([sys.executable, 'ai_style_tests.py', f'program_{x}.py'], cwd='example', stdout=subprocess.PIPE, check=True).stdout.decode(); assert 'FAILED' not in o; f[x], f['r'] = re.search(r'misses by ([\d.]+) .* by ([\d.]+)', o).groups()
out = subprocess.run([sys.executable, '../witness.py', 'future', '--data', 'birds.csv', '--date', 'day', '--cut', '2025-06-30', '--run', 'python3 program_a.py {in} {out}'], cwd='example', stdout=subprocess.PIPE).stdout.decode().replace('\r', ''); os.remove('example/witness-log.jsonl'); assert out.startswith('IT PEEKS')
for k, v in {'__OUT__': html.escape(out.strip()), '__A__': f['a'], '__B__': f['b'], '__RIVAL__': f['r'], '__BIRDS__': '[' + ','.join(r['birds'] for r in rows) + ']', '__CUT__': str([r['day'] for r in rows].index('2025-06-30')), '__STATUS__': open('STATUS.txt', encoding='utf8').read().strip()}.items(): assert k in t; t = t.replace(k, v)
open('index.html', 'w', encoding='utf8').write(t); print(f)
