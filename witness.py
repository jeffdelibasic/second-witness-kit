#!/usr/bin/env python3
"""Second Witness, sample version 0.0.2. Needs only Python 3.8 or newer. MIT licence.

  python3 witness.py lock claim.md                    lock a claim before you know the result
  python3 witness.py check                            has a locked file changed since?
  python3 witness.py future --data birds.csv --date day --cut 2025-10-01 --run "python3 my_program.py {in} {out}"
                                                      does the program peek at the future?
  python3 witness.py brief --purpose purpose.md my_program.py
                                                      write a brief for someone who did not build it
  python3 witness.py record --not-checked "..."       what was checked, and what was not

The tool itself writes only in the folder you start it from, and sends nothing anywhere. But "future" starts YOUR
program, and that can do whatever it can always do, also to your files. Work in a copy of your folder.
"""
import argparse, csv, datetime, hashlib, json, os, random, re, shlex, subprocess, sys, tempfile

LOG = 'witness-log.jsonl'
DAY = re.compile(r'\d{4}-\d{2}-\d{2}')

def now(): return datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
class Bad(Exception): pass
def stop(why): raise Bad(why)
def print_of(path):
    try:
        with open(path, 'rb') as f: return hashlib.sha256(f.read()).hexdigest()
    except OSError as e: stop(f'cannot read {path}: {e.strerror}')
def note(what, **more):
    with open(LOG, 'a', encoding='utf8') as f: f.write(json.dumps({'what': what, 'at': now(), **more}) + '\n')
def notes():
    if not os.path.exists(LOG): return []
    with open(LOG, encoding='utf8') as f: return [json.loads(l) for l in f if l.strip()]
def locks(): return {x['file']: x for x in notes() if x['what'] == 'lock'}

def lock(a):
    done = locks()
    for f in a.files:
        if f in done: stop(f'{f} was already locked on {done[f]["at"]}. A lock is not replaced: write a new claim in a new file.')
        print_of(f)
    for f in a.files:
        h = print_of(f); note('lock', file=f, fingerprint=h); print(f'locked  {f}\n        {h}')
    print('This shows that the file has not changed since. The date is only your own computer\'s word:\n'
          'send the fingerprint to someone, or post it in public, and they can vouch for the date.')

def changed(): return [f for f, x in locks().items() if not os.path.exists(f) or print_of(f) != x['fingerprint']]
def check(a):
    if not locks(): stop('nothing has been locked here yet.')
    bad = changed()
    for f, x in locks().items(): print('CHANGED ' if f in bad else 'same    ', f, '  locked', x['at'])
    sys.exit(1 if bad else 0)

def table(path):
    try:
        with open(path, newline='', encoding='utf-8-sig') as f: rows = list(csv.reader(f))
    except (OSError, UnicodeDecodeError) as e: stop(f'cannot read {path} as a CSV table: {e}')
    if len(rows) < 2: stop(f'{path} has no rows.')
    head = rows[0]
    if len(set(head)) != len(head): stop(f'{path}: two columns have the same name.')
    for i, r in enumerate(rows[1:], 2):
        if len(r) != len(head): stop(f'{path}, line {i}: {len(r)} cells where the heading has {len(head)}.')
    return head, rows[1:]
def dates(path, head, rows, col):
    if col not in head: stop(f'{path} has no column "{col}". It has: {", ".join(head)}')
    c = head.index(col)
    for i, r in enumerate(rows, 2):
        if not DAY.fullmatch(r[c]): stop(f'{path}, line {i}: "{r[c]}" is not a date like 2025-10-01. Dates are never guessed.')
    return c
def number(x):
    try: float(x); return True
    except ValueError: return False

def words(run, windows=os.name == 'nt'):
    if not windows: return shlex.split(run)
    return [x[1:-1] if len(x) > 1 and x[0] == x[-1] and x[0] in '"\'' else x for x in shlex.split(run, posix=False)]

def future(a):
    if '{in}' not in a.run or '{out}' not in a.run: stop('--run must contain {in} and {out}, where your program takes its data and leaves its answers.')
    if not DAY.fullmatch(a.cut): stop('--cut must be a date like 2025-10-01.')
    head, rows = table(a.data); c = dates(a.data, head, rows, a.date); late = [i for i, r in enumerate(rows) if r[c] > a.cut]
    if not late or len(late) == len(rows): stop(f'the cut {a.cut} must have rows on both sides.')
    cols = [i for i, h in enumerate(head) if i != c and (h in a.columns if a.columns else all(number(r[i]) or r[i] == '' for r in rows))]
    if a.columns and len(cols) != len(set(a.columns)): stop('--columns names a column that is not there.')
    if not cols: stop('no column with numbers to change. Name one with --columns.')
    dice = random.Random(1)
    def scaled(r): return [(str(int(x) * 3 + 7) if re.fullmatch(r'-?\d+', x) else repr(float(x) * 3 + 7)) if i in cols and number(x) else x for i, x in enumerate(r)]
    def mixed():
        out = [list(r) for r in rows]
        for i in cols:
            v = [rows[k][i] for k in late]; dice.shuffle(v)
            for k, x in zip(late, v): out[k][i] = x
        return out
    after = set(late)
    def every(f): return [[f(x) if k in cols and number(x) else x for k, x in enumerate(r)] if i in after else r for i, r in enumerate(rows)]
    LARGER, MIXED, GONE, ZERO, MINUS = 'made larger', 'mixed up', 'taken away', 'set to zero', 'made negative'
    worlds = [(LARGER, [scaled(r) if i in after else r for i, r in enumerate(rows)]), (MIXED, mixed()), (GONE, [r for i, r in enumerate(rows) if i not in after]), (ZERO, every(lambda x: '0')), (MINUS, every(lambda x: str(-int(x) - 1) if re.fullmatch(r'\d+', x) else repr(-abs(float(x)) - 1)))]
    with open(a.data, 'rb') as f: own = f.read()
    def untouched():
        try:
            with open(a.data, 'rb') as f: same = f.read() == own
        except OSError: same = False
        if same: return
        n = 0
        while os.path.exists(f'{a.data}.before{n or ""}'): n += 1
        keep = f'{a.data}.before{n or ""}'
        with open(keep, 'xb') as f: f.write(own)
        why = f'your program changed or deleted your own data file, {a.data}. As it was before, it is now in {keep}. Nothing can be said about peeking.'
        note('future', program=a.run, data=a.data, cut=a.cut, verdict='CANNOT TELL', details=[why]); stop(why)
    with tempfile.TemporaryDirectory() as t:
        def answers(data, name):
            src, out = os.path.join(t, name + '-in.csv'), os.path.join(t, name + '-out.csv')
            with open(src, 'w', newline='', encoding='utf8') as f: csv.writer(f).writerows([head] + data)
            cmd = [x.replace('{in}', src).replace('{out}', out) for x in words(a.run)]
            if cmd[0] in ('python', 'python3', 'py'): cmd[0] = sys.executable   # the Python that runs this tool
            try: p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=a.minutes * 60)
            except FileNotFoundError: stop(f'cannot start "{cmd[0]}".')
            except subprocess.TimeoutExpired: untouched(); return None, f'took longer than {a.minutes} minutes'
            untouched()
            if p.returncode or not os.path.exists(out): return None, 'the program failed: ' + (p.stdout.decode('utf8', 'replace').strip().splitlines() or ['no message'])[-1]
            try: h, r = table(out); k = dates('the answers', h, r, a.date)
            except Bad as e: return None, f'its answers cannot be read: {str(e).replace(out, "the answers")}'
            got = {'before': {}, 'after': {}}
            for x in r: got['before' if x[k] <= a.cut else 'after'].setdefault(x[k], []).append(x)
            return got, None
        first, why = answers(rows, 'first')
        if why: stop(why)
        if not first['before']: stop(f'the program gives no answers up to {a.cut}, so there is nothing to compare.')
        again, why = answers(rows, 'again')
        if why or again != first: verdict, lines, moved = 'CANNOT TELL', ['the program gives different answers for the same data. Fix its random seed first.'], []
        else:
            lines, moved, lost, alive, ran = [], set(), set(), False, set()
            for name, data in worlds:
                got, why = answers(data, 'world'); say = f'later {"rows" if name == GONE else "numbers"} {name}: '
                if why: lines.append(say + f'no result, {why}'); continue
                ran.add(name); b, n = first['before'], got['before']; m = {d for d in b if d in n and b[d] != n[d]} | (set(n) - set(b)); gone = set(b) - set(n); moved |= m; lost |= gone
                if name != GONE: alive = alive or got['after'] != first['after']
                lines.append(say + f'{len(m)} of {len(b)} earlier days changed' + (f', first {min(m)}, last {max(m)}' if m else '') + (f'; {len(gone)} earlier days got no answer any more' if gone else ''))
            verdict = 'IT PEEKS' if moved else 'CANNOT TELL' if lost or not {LARGER, MIXED, GONE} <= ran or not alive else 'NO PEEKING FOUND'
            if verdict == 'CANNOT TELL': lines.append('answers that are still there stay the same, but some earlier days lose theirs. Ask why: the program may be waiting for later data.' if lost else 'not every main change could be tried.' if not {LARGER, MIXED, GONE} <= ran else 'the later answers did not change either, so the program may not be reading this data at all.')
    print(f'{verdict}\nUp to {a.cut} nothing in the data was changed. Changed after it: {", ".join(head[i] for i in cols)}.')
    for l in lines: print('  -', l)
    if verdict == 'NO PEEKING FOUND': print('This covers one cut, these changes and these columns. It is not a proof.')
    note('future', program=a.run, data=a.data, cut=a.cut, verdict=verdict, details=lines); sys.exit({'NO PEEKING FOUND': 0, 'IT PEEKS': 1}.get(verdict, 2))

def brief(a):
    try:
        with open(a.purpose, encoding='utf8') as f: why = f.read().strip()
    except OSError as e: stop(f'cannot read {a.purpose}: {e.strerror}')
    if not why: stop(f'{a.purpose} is empty.')
    files = '\n'.join(f'- `{f}`  (fingerprint {print_of(f)[:12]})' for f in a.files)
    text = f'''# Please check this program

You did not build it. I would like to know where it is wrong, and I am not a programmer.

## What it is for
{why}

## Files
{files}

## Please
1. Say in plain words what the program really does. Do this before you read any test.
2. Compare that with what it is for. Where do they differ?
3. Work out one result again in your own way, without copying its code. Do you get the same?
4. Look for an answer that uses something it could not have known at the time.
5. Look at the tests. Name one mistake that they would not notice. Plant it and see.
6. Is anything compared unfairly, or called by a word that says more than the number?

Write each finding down as you go. End with: right, partly right or wrong for each point, and **what you could not check**.
Change nothing.
'''
    if os.path.exists('brief.md'): stop('brief.md is already here. Rename it first.')
    with open('brief.md', 'w', encoding='utf8') as f: f.write(text)
    note('brief', files=a.files); print('wrote brief.md. Read it before you send it, and leave your own conclusions out: they would steer the checker.')

def record(a):
    if len(a.not_checked.split()) < 3: stop('say in a few words what was not checked. There is always something.')
    n, bad = notes(), changed(); out = ['# What was checked', '', f'Made {now()} with Second Witness, sample version 0.0.2.', '', '## Claims locked']
    out += [f'- `{x["file"]}`, locked {x["at"]}, {"**CHANGED SINCE**" if x["file"] in bad else "unchanged since"}. Fingerprint `{x["fingerprint"]}`' for x in n if x['what'] == 'lock'] or ['- none']
    out += ['', '## Does it peek at the future?']
    for x in n:
        if x['what'] == 'future': out += [f'- **{x["verdict"]}**: `{x["program"]}`, cut {x["cut"]}, {x["at"]}'] + [f'  - {l}' for l in x['details']]
    if out[-1].startswith('## '): out.append('- not tested')
    out += ['', '## Checked by someone who did not build it', f'- {a.witness}' if a.witness else '- **nobody yet**', '', '## Not checked', f'- {a.not_checked}', '']
    with open('record.md', 'w', encoding='utf8') as f: f.write('\n'.join(out))
    print('wrote record.md. Put it next to the result.')

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest='do', metavar='what'); s.required = True
q = s.add_parser('lock'); q.add_argument('files', nargs='+'); q.set_defaults(f=lock)
q = s.add_parser('check'); q.set_defaults(f=check)
q = s.add_parser('future'); q.add_argument('--data', required=True); q.add_argument('--date', required=True, help='name of the date column, in the data and in the answers'); q.add_argument('--cut', required=True); q.add_argument('--run', required=True); q.add_argument('--columns', nargs='+'); q.add_argument('--minutes', type=float, default=10); q.set_defaults(f=future)
q = s.add_parser('brief'); q.add_argument('--purpose', required=True); q.add_argument('files', nargs='+'); q.set_defaults(f=brief)
q = s.add_parser('record'); q.add_argument('--not-checked', required=True); q.add_argument('--witness', help='who checked it, and what they said'); q.set_defaults(f=record)
if __name__ == '__main__':
    a = p.parse_args()
    try: a.f(a)
    except Bad as e: sys.exit('STOPPED: ' + str(e))
