"""Makes birds.csv: invented counts at an invented feeder, two years, one row a day."""
import csv, datetime, math, random
r = random.Random(20261231); level = 0.0
with open('birds.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['day', 'birds'])
    for i in range(730):
        d = datetime.date(2024, 1, 1) + datetime.timedelta(i); level = 0.93 * level + r.gauss(0, 3)
        w.writerow([d.isoformat(), max(0, round(48 + 16 * math.cos(2 * math.pi * (i - 20) / 365) + level + r.gauss(0, 9)))])
