"""Deterministic input generation; CSV timings are median of 5 runs."""
import csv, random, statistics
from pathlib import Path
from engine import SEARCH,CSP,search,schedule
base=Path(__file__).resolve().parent

def measure(f):
    runs=[f() for _ in range(5)]
    return dict(runs[0],ms=round(statistics.median(x['ms'] for x in runs),4))

def main():
    with (base/'search.csv').open('w',newline='') as file:
        out=csv.writer(file); out.writerow('size case method found moves cost expanded ms'.split())
        for n in (10,20,50):
            for case,p in [('uniform',.10),('weighted',.25),('blocked',.20)]:
                rng=random.Random(n)
                grid=[['#' if rng.random()<p else '~' if case!='uniform' and rng.random()<.3 else '.' for c in range(n)] for r in range(n)]
                for i in range(n): grid[0][i]=grid[i][-1]='.'
                if case=='blocked': grid[n//2]=['#']*n
                for m in SEARCH:
                    a=measure(lambda:search(grid,(0,0),(n-1,n-1),m))
                    out.writerow([n,case,m,a['path'] is not None,a['moves'],a['cost'],a['expanded'],a['ms']])
    with (base/'scheduling.csv').open('w',newline='') as file:
        out=csv.writer(file); out.writerow('tasks robots case method status calls backtracks ms'.split())
        for n in (4,8,12):
            count=n//4+1
            for case in ('feasible','conflict'):
                robots={f'R{i}':[1,2,3,4] for i in range(count)}
                tasks={str(i):({'after':[str(i-count)]} if i>=count else {}) for i in range(n)}
                if case=='conflict':
                    for k in ('0','1'): tasks[k]=dict(eligible=['R0'],latest=1)
                d=dict(tasks=tasks,robots=robots,slots=[12]*4)
                for m in CSP:
                    a=measure(lambda:schedule(d,{k:8 for k in tasks},m))
                    out.writerow([n,count,case,m,a['status'],a['calls'],a['backtracks'],a['ms']])
if __name__=='__main__': main()

