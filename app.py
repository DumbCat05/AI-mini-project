"""Launch with python app.py, or python app.py --cli [scenario.json]."""
import json, sys
from pathlib import Path
from engine import SEARCH,CSP,simulate

EXAMPLE = Path(__file__).with_name('example.json')

def gui():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    root = tk.Tk()
    root.title('Warehouse Robot Planner')
    bar = ttk.Frame(root); bar.pack(fill='x')
    body = ttk.Panedwindow(root,orient='horizontal'); body.pack(fill='both',expand=True)
    left = ttk.Frame(body); right = ttk.Frame(body); body.add(left); body.add(right)
    ttk.Label(left,text='Scenario • edit JSON, then recalculate').pack()
    editor = tk.Text(left,width=42,height=32,undo=True); editor.pack(fill='both',expand=True)
    def load(path):
        if path:
            editor.delete('1.0','end'); editor.insert('1.0',Path(path).read_text(encoding='utf-8-sig'))
    load(EXAMPLE)
    def combo(values,default):
        v = ttk.Combobox(bar,values=values,state='readonly',width=10); v.set(default); v.pack(side='left'); return v
    alg = combo(SEARCH,'A*'); solver = combo(CSP,'MRV+FC')
    ttk.Button(bar,text='Open JSON',command=lambda:load(filedialog.askopenfilename())).pack(side='left')
    ttk.Button(bar,text='Restore example',command=lambda:load(EXAMPLE)).pack(side='left')
    canvas = tk.Canvas(right,width=440,height=310,bg='white'); canvas.pack(fill='both',expand=True)
    out = tk.Text(right,width=75,height=14); out.pack(fill='x')
    choice = ttk.Combobox(right,state='readonly'); choice.pack(fill='x')
    state = {}
    def draw(*_):
        canvas.delete('all')
        if not state: return
        d,routes = state['d'],state['routes']
        grid = d['grid']; size = min(420/len(grid[0]),300/len(grid))
        for r,row in enumerate(grid):
            for c,v in enumerate(row):
                x,y=c*size,r*size
                canvas.create_rectangle(x,y,x+size,y+size,fill={'#':'#56616d','~':'#f7cb76','.':'white'}.get(v,'#cce8da'))
                if v not in '.#~': canvas.create_text(x+size*.2,y+size*.2,text=v)
        if choice.get() not in routes: return
        for leg,color,offset in zip(routes[choice.get()],['#005ca8','#b34600'],[.43,.57]):
            coords=[axis for r,c in leg['path'] or [] for axis in ((c+offset)*size,(r+offset)*size)]
            if len(coords)>=4: canvas.create_line(*coords,fill=color,width=2,arrow='last')
    choice.bind('<<ComboboxSelected>>',draw)
    def run():
        try:
            d=json.loads(editor.get('1.0','end')); routes,durations,s=simulate(d,alg.get(),solver.get())
        except Exception as e:
            state.clear(); draw(); out.delete('1.0','end'); choice.set(''); messagebox.showerror('Invalid scenario',str(e)); return
        state.update(d=d,routes=routes); choice['values']=list(routes); choice.set(next(iter(routes),''))
        draw(); out.delete('1.0','end')
        out.insert('end',f"{s['status'].upper()} | {s['calls']} calls, {s['backtracks']} backtracks, {s['ms']:.3f} ms\n")
        for k,legs in routes.items():
            a=s['assignments'].get(k)
            out.insert('end',f"\n{k}: {durations[k]} min | "+(f"{a[0]}, slot {a[1]}" if a else 'unassigned')+'\n')
            for label,p in zip(('out','back'),legs):
                out.insert('end',f"  {label}: {p['moves']} moves, {p['cost']} min, {p['expanded']} expanded, {p['ms']:.3f} ms\n" if p['path'] else '  No path\n')
    ttk.Button(bar,text='Recalculate',command=run).pack(side='left')
    ttk.Label(right,text='Select task above • blue: outward • orange: return').pack()
    run(); root.mainloop()

if __name__=='__main__':
    if '--cli' in sys.argv:
        d=json.loads((Path(sys.argv[2]) if len(sys.argv)>2 else EXAMPLE).read_text(encoding='utf-8-sig'))
        routes,durations,s=simulate(d)
        print(json.dumps(dict(routes=routes,minutes=durations,schedule=s),indent=2))
    else: gui()

