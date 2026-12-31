"""Expected number of birds for every day, from the days before it.  python3 program_b.py birds.csv answers.csv"""
import csv, sys

rows = list(csv.DictReader(open(sys.argv[1])))
birds = [int(r['birds']) for r in rows]

# take the noise out: average over the week that ends on each day
smooth = []
for i in range(len(birds)):
    week = birds[max(0, i - 6): i + 1]
    smooth.append(sum(week) / len(week))

with open(sys.argv[2], 'w', newline='') as f:
    out = csv.writer(f)
    out.writerow(['day', 'expected'])
    for i in range(7, len(birds)):
        out.writerow([rows[i]['day'], round(smooth[i - 1], 2)])   # yesterday's smoothed count
