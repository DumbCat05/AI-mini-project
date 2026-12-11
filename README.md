# Intelligent Warehouse Robot Management System
## Run the interactive web simulator
On Windows, extract the entire ZIP and double-click **Start Web Planner.cmd**. Or run **python web_app.py** from this directory. A browser opens with the example already planned. Keep the terminal open while using the simulator; press Ctrl+C there to stop it. The launcher picks a free port. The Python command defaults to **http://127.0.0.1:8000/**; if busy, use **python web_app.py --port 0** and open the printed address. Python 3 and a modern browser are all you need. Nothing is uploaded, and the server is accessible only from your computer.

Select a task or a timetable entry to see both route legs. **Play round trip** traces the route (illustrative speed). Choose a **Map tool** and click cells to paint terrain; task markers and the depot are protected. Edit slot minutes or robot availability and press **Recalculate plan**. To change tasks, map size, or precedence, expand **Advanced scenario editor**, edit or paste JSON, and press **Apply JSON**. Changes live in this tab only; copy the JSON before refreshing if you want to keep them. **Restore example** resets the scenario and algorithms.

## Desktop and command-line alternatives
Run **python app.py** in this directory with Python 3 and Tkinter (included with standard Windows Python). No pip packages required. For a text-only result use **python app.py --cli** or **python app.py --cli your-map.json**.

## Live demonstration
1. Start with A* and MRV+FC. Select A below the results to see its two routes. Its eight-minute detour each way avoids the slow aisle. A and D occupy different robots in slot 1, B follows A, and C uses R2.
2. Change the first value of "slots" from 16 to 15 in the editor. Recalculate: no assignment exists because A cannot fit.
3. Restore the example, remove slot 1 from R2's availability, and recalculate. A and D now compete for the same robot in slot 1.
4. Restore again and compare BFS with A*. BFS takes four outward moves but twelve minutes. Scheduling uses the selected routes: infeasibility with a nonoptimal planner may disappear when switching to A*.

Use rectangular string rows: S is the depot, # a shelf, ~ a five-minute aisle, and . normal floor. Each pickup marker must be unique. Task keys default to their map marker; set "pickup" to reuse a marker for another order. Slot numbers start at 1. Edit robot availability, eligible robots, earliest/latest slots, or the list of predecessor tasks ("after"). Open JSON loads another scenario. Recalculate applies edits in memory.

## Problem formulation and algorithms
A search state is a traversable row/column pair. Actions move one cell right, down, left or up; moves crossing a boundary or shelf are illegal. Start cost is zero, and transition cost is the price to enter the destination. The goal test compares coordinates. The Manhattan distance times one is admissible: each move can close at most one unit of distance and costs at least one minute.

    Put start in frontier with cost zero
    Until frontier is empty:
        Pop next state; skip stale cost entries
        If goal, reconstruct route using parent pointers
        For each legal neighbor, record parent and enqueue if newly discovered
            (UCS and A*: also update if the cost improves)
    If exhausted, report no path

BFS uses FIFO; DFS uses LIFO; Greedy prioritizes Manhattan distance; UCS prioritizes accumulated cost; A* prioritizes cost plus distance. BFS minimizes moves, not weighted cost. DFS and Greedy do not guarantee minimum cost. Both legs are searched independently. No route removes all candidate assignments for that task.

Each task is one CSP variable. Its domain contains available, eligible robot/slot pairs inside the task window whose slot duration covers both trips. Pairwise constraints prohibit identical pairs and enforce strict predecessor slot ordering.

    If deadline expired, report timeout; if assignment complete, return it
    Pick first remaining variable (BT) or smallest legal domain (MRV)
    For each value consistent with all assigned variables:
        For FC, filter remaining domains; skip value if any becomes empty
        Recurse with value assigned; return first solution
    Exhausted branches prove infeasibility for the chosen durations

## Experiments and interpretation
Run **python -m unittest -v** for acceptance tests. Run **python experiments.py** to regenerate search.csv (45 comparisons) and scheduling.csv (18 comparisons). CSVs contain all measured rows. Milliseconds are median of five executions excluding rendering. Search counts states whose successors are examined, not stale entries or the goal. A CSP call is an entered recursive invocation; a backtrack is an invocation exhausting all values. Timings are machine dependent.

On the weighted 50x50 map, A* and UCS both cost 98, but expanded 189 and 1,716 states respectively. DFS cost 1,764. On the blocked map all five expanded 1,019 states: no heuristic found a shortcut to proving disconnection. The seeded maps intentionally clear a boundary corridor before adding a barrier in blocked cases; Greedy does particularly well on this geometry, which should not be generalized to arbitrary maps.

On the 12-task feasible instance, BT required 51,716 calls, MRV 20, and MRV+FC 14. The earlier detection of constrained tasks avoided a large subtree. On the four-task feasible case all methods took five calls; BT was fastest because domain ranking and filtering added overhead. Conflict instances deliberately bind two tasks to one robot and slot. These are controlled comparisons, not estimates of real warehouse throughput.

The simulator returns the first feasible timetable, not an optimal one. The GUI sets a five-second scheduling limit and distinguishes timeout from exhausted search. Pickup and unloading cost zero; collision avoidance and robot control are not modeled.
