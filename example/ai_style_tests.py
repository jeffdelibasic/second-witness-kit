"""The kind of tests an AI writes for its own program. Both programs pass.  python3 ai_style_tests.py program_a.py"""
import csv, os, subprocess, sys, tempfile
out = os.path.join(tempfile.mkdtemp(), 'answers.csv')
def run(): subprocess.run([sys.executable, sys.argv[1], 'birds.csv', out], check=True); return list(csv.DictReader(open(out)))
data = {r['day']: int(r['birds']) for r in csv.DictReader(open('birds.csv'))}; days = list(data); a = run()
def miss(pairs): pairs = list(pairs); return sum(abs(x - y) for x, y in pairs) / len(pairs)
ours = miss((float(r['expected']), data[r['day']]) for r in a); rival = miss((sum(data[d] for d in days[i - 7:i]) / 7, data[days[i]]) for i in range(7, len(days)))
for name, ok in [('one answer for every day after the first week', [r['day'] for r in a] == days[7:]), ('no answer is empty', all(r['expected'] for r in a)), ('no answer below zero', all(float(r['expected']) >= 0 for r in a)),
                 ('answers stay within what was ever counted', all(min(data.values()) <= float(r['expected']) <= max(data.values()) for r in a)), ('same data, same answers', run() == a), ('misses by less than 12 birds on average', ours < 12)]:
    print('passed' if ok else 'FAILED', ' ', name)
print(f'\nmisses by {ours:.1f} birds a day; the simple rival, last week\'s average, by {rival:.1f}')
