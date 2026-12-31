"""Tries the tool on programs with known faults and on bad input.  python3 test_witness.py
Written by the same author as the tool, so passing here is the weakest evidence there is. See STATUS in README.md."""
import csv, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); T = tempfile.mkdtemp(); PY = sys.executable; bad = 0
def w(*a, d=T): p = subprocess.run([PY, os.path.join(HERE, 'witness.py'), *a], cwd=d, stdout=subprocess.PIPE, stderr=subprocess.STDOUT); return p.returncode, p.stdout.decode()
def see(name, got, code, text):
    global bad; ok = got[0] == code and text in got[1]; bad += not ok; print('ok    ' if ok else 'WRONG ', name, '' if ok else got)
def put(name, text):
    with open(os.path.join(T, name), 'w') as f: f.write(text)
put('d.csv', 'day,site,n,t\n' + ''.join(f'2025-01-{i:02d},s{i%2},{i*7%11+3},{i*5%13/2}\n' for i in range(1, 32)))
HEAD = 'import csv,sys,random,os\nR=list(csv.DictReader(open(sys.argv[1])));N=[float(r["n"]) for r in R];X=[float(r["t"] or 0) for r in R];L=len(N)\n'
END = '\nwith open(sys.argv[2],"w",newline="") as f:\n o=csv.writer(f);o.writerow(["day","a"]);[o.writerow([r["day"],a]) for r,a in zip(R,A)]\n'
def prog(name, body): put(name, HEAD + body + END)
def fut(name, *more, cut='2025-01-15', data='d.csv', date='day'): return w('future', '--data', data, '--date', date, '--cut', cut, '--run', f'"{PY}" {name} {{in}} {{out}}', *more)
for name, body, code, text in [
    ('honest: sum so far', 'A=[sum(N[:i+1]) for i in range(L)]', 0, 'NO PEEKING'), ('honest: both columns', 'A=[max(N[:i+1])+max(X[:i+1]) for i in range(L)]', 0, 'NO PEEKING'),
    ('peeks: average of the whole file', 'm=sum(N)/L;A=[x-m for x in N]', 1, 'IT PEEKS'), ('peeks: tomorrow', 'A=N[1:]+[0]', 1, 'IT PEEKS'), ('peeks: only in the second column', 'm=max(X);A=[x/m for x in X]', 1, 'IT PEEKS'),
    ('peeks: rank in the whole file', 'S=sorted(N);A=[S.index(x) for x in N]', 1, 'IT PEEKS'), ('peeks: only at how many rows there are', 'A=[x/L for x in N]', 1, 'IT PEEKS'), ('peeks: only at the order of later rows', 'k=N[20]>N[25];A=[x+(N[20]*2-N[25] if L>25 else 0) for x in N]', 1, 'IT PEEKS'),
    ('dice without a seed', 'A=[x+random.random() for x in N]', 2, 'different answers'), ('does not read the data', 'A=[1]*L', 2, 'may not be reading'), ('needs all rows', 'assert L==31;A=N', 2, 'not every main change'), ('fails at once', 'A=1/0', 1, 'STOPPED'),
    ('Codex: peeks only when a later number is negative', 'A=[x+(1 if min(N)<0 else 0) for x in N]', 1, 'made negative: 15 of 15'), ('peeks only when a later number is zero', 'A=[x+(1 if 0 in N else 0) for x in N]', 1, 'set to zero: 15 of 15'),
    ('Codex: honest, but holds back the newest day', 'R=R[:-1];A=N', 2, 'waiting for later data'), ('Codex: spoilt answers in a changed world', 'A=N;R=R if max(N)<20 else [dict(r,day="x") for r in R]', 2, 'cannot be read'),
    ('honest, refuses negative numbers', 'assert min(N)>=0;A=N', 0, 'NO PEEKING')]:
    prog('p.py', body); see(name, fut('p.py'), code, text)
put('own.csv', open(os.path.join(T, 'd.csv')).read()); was = open(os.path.join(T, 'own.csv')).read()
for name, body in [('Codex: program overwrites the data', 'open("own.csv","w").write("gone");A=N'), ('program deletes the data', 'os.path.exists("own.csv") and os.remove("own.csv");A=N')]:
    prog('p.py', body); see(name, fut('p.py', data='own.csv'), 1, 'changed or deleted your own data'); k = [f for f in os.listdir(T) if f.startswith('own.csv.before')]; see('   and the original is kept', (0, str(len(k) == 1 and open(os.path.join(T, k[0])).read() == was)), 0, 'True'); put('own.csv', was); os.remove(os.path.join(T, k[0]))
sys.path.insert(0, HERE); import witness; see('Codex: Windows paths stay whole', (0, str(witness.words('python "C:\\my dir\\p.py" C:\\x\\y.py {in} {out}', True))), 0, str(['python', 'C:\\my dir\\p.py', 'C:\\x\\y.py', '{in}', '{out}']))
prog('p.py', 'A=N'); see('cut without a later side', fut('p.py', cut='2025-01-31'), 1, 'both sides'); see('cut that is not a date', fut('p.py', cut='15/1/2025'), 1, 'STOPPED'); see('no such date column', fut('p.py', date='date'), 1, 'no column'); see('no such number column', fut('p.py', '--columns', 'zz'), 1, 'STOPPED')
put('e.csv', 'day,n,t\n1/2/2025,3,1\n2/2/2025,4,1\n'); see('dates are not guessed', fut('p.py', data='e.csv'), 1, 'never guessed'); put('e.csv', 'day,n,t\n2025-01-01,3\n'); see('a row with a cell too few', fut('p.py', data='e.csv'), 1, 'line 2'); see('no such file', fut('p.py', data='zz.csv'), 1, 'cannot read')
put('claim.md', 'It will be 5% better.'); see('record before anything', w('record', '--not-checked', 'nearly everything else'), 0, 'wrote'); see('lock', w('lock', 'claim.md'), 0, 'locked'); see('no second lock', w('lock', 'claim.md'), 1, 'already locked'); see('unchanged', w('check'), 0, 'same'); put('claim.md', 'It will be 4% better.'); see('a changed claim is seen', w('check'), 1, 'CHANGED')
see('"nothing" is no answer', w('record', '--not-checked', 'nothing'), 1, 'always something'); see('record', w('record', '--not-checked', 'the real shops were not seen'), 0, 'wrote'); r = open(os.path.join(T, 'record.md')).read(); see('the record tells of the changed claim, the peeking and the missing witness', (0, str('CHANGED SINCE' in r and 'IT PEEKS' in r and 'nobody yet' in r)), 0, 'True')
put('why.md', 'Counts birds.'); see('brief', w('brief', '--purpose', 'why.md', 'p.py'), 0, 'wrote'); see('brief is not overwritten', w('brief', '--purpose', 'why.md', 'p.py'), 1, 'already here'); see('lock of a missing file', w('lock', 'zz'), 1, 'cannot read')
print('\nwrong:', bad); sys.exit(bool(bad))
