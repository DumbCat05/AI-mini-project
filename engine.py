"""Warehouse graph search and finite-domain scheduling; standard library only."""
from collections import deque
from heapq import heappop, heappush
from itertools import count
from time import perf_counter

SEARCH = ['BFS','DFS','UCS','Greedy','A*']
CSP = ['BT','MRV','MRV+FC']

def search(grid, start, goal, method='A*'):
    t = perf_counter()
    serial = count()
    queue = deque([start])
    heap = [(0,next(serial),start,0)]
    weighted = method in ('UCS','A*')
    linear = method in ('BFS','DFS')
    parent, cost = {start:None}, {start:0}
    expanded = 0
    path = None
    while queue if linear else heap:
        if linear:
            p = queue.popleft() if method=='BFS' else queue.pop()
        else:
            _,_,p,g = heappop(heap)
            if g != cost[p]: continue
        if p == goal:
            path = []
            while p is not None:
                path.append(p)
                p = parent[p]
            path.reverse()
            break
        expanded += 1
        for dr,dc in ((0,1),(1,0),(0,-1),(-1,0)):
            r,c = q = (p[0]+dr,p[1]+dc)
            if not (0<=r<len(grid) and 0<=c<len(grid[0])) or grid[r][c]=='#': continue
            g = cost[p] + (5 if grid[r][c]=='~' else 1)
            if q in parent and (not weighted or g>=cost[q]): continue
            parent[q],cost[q] = p,g
            h = abs(goal[0]-r)+abs(goal[1]-c)
            if linear: queue.append(q)
            else: heappush(heap,(g if method=='UCS' else h if method=='Greedy' else g+h,next(serial),q,g))
    return dict(path=path,moves=len(path)-1 if path else None,cost=cost.get(goal),expanded=expanded,ms=(perf_counter()-t)*1000)

def schedule(d,durations,method='MRV+FC',limit=None):
    t = perf_counter()
    tasks = d['tasks']
    domains = {k:[(r,i) for r,avail in d['robots'].items() for i in avail
                  if r in v.get('eligible',d['robots']) and v.get('earliest',1)<=i<=v.get('latest',len(d['slots']))
                  and durations[k] is not None and durations[k]<=d['slots'][i-1]]
               for k,v in tasks.items()}
    calls = backs = 0
    chosen = {}
    def compatible(a,x,b,y):
        return x!=y and (b not in tasks[a].get('after',[]) or x[1]>y[1]) and (a not in tasks[b].get('after',[]) or x[1]<y[1])
    def visit(ds):
        nonlocal calls,backs
        calls += 1
        if limit is not None and perf_counter()-t>=limit: raise TimeoutError
        if not ds: return True
        def legal(k):
            return [x for x in ds[k] if all(compatible(k,x,b,y) for b,y in chosen.items())]
        k = next(iter(ds)) if method=='BT' else min(ds,key=lambda k:len(legal(k)))
        for x in legal(k):
            rest = {b:ys for b,ys in ds.items() if b!=k}
            if method=='MRV+FC':
                rest = {b:[y for y in ys if compatible(k,x,b,y)] for b,ys in rest.items()}
                if not all(rest.values()): continue
            chosen[k] = x
            if visit(rest): return True
            del chosen[k]
        backs += 1
        return False
    try: status = 'feasible' if visit(domains) else 'infeasible'
    except TimeoutError: status = 'timeout'
    return dict(status=status,assignments=dict(chosen) if status=='feasible' else {},calls=calls,backtracks=backs,ms=(perf_counter()-t)*1000)

def simulate(d,method='A*',solver='MRV+FC',limit=5):
    grid = d['grid']
    if not grid or not grid[0] or any(len(row)!=len(grid[0]) for row in grid): raise ValueError('Use a rectangular grid.')
    slots,robots,tasks = d['slots'],d['robots'],d['tasks']
    if any(type(n)!=int or n<=0 for n in slots): raise ValueError('Slot lengths must be positive integers.')
    if any(type(i)!=int or not 1<=i<=len(slots) for avail in robots.values() for i in avail): raise ValueError('Invalid available slot.')
    def locate(ch):
        hits = [(r,c) for r,row in enumerate(grid) for c,v in enumerate(row) if v==ch]
        if len(hits)!=1: raise ValueError('Expected exactly one map marker: '+ch)
        return hits[0]
    start = locate('S')
    routes = {}
    for k,v in tasks.items():
        if set(v.get('after',[]))-tasks.keys() or k in v.get('after',[]): raise ValueError('Invalid predecessor for '+k)
        if set(v.get('eligible',[]))-robots.keys(): raise ValueError('Unknown eligible robot for '+k)
        goal = locate(v.get('pickup',k))
        routes[k] = [search(grid,start,goal,method),search(grid,goal,start,method)]
    durations = {k:sum(p['cost'] for p in legs) if all(p['path'] for p in legs) else None for k,legs in routes.items()}
    return routes,durations,schedule(d,durations,solver,limit)

