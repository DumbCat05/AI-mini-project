import json, unittest
from app import EXAMPLE
from engine import *

class Tests(unittest.TestCase):
    def setUp(self): self.d=json.loads(EXAMPLE.read_text())
    def test_routes(self):
        g=self.d['grid']
        for m in SEARCH:
            self.assertEqual(search(g,(0,0),(0,0),m)['cost'],0)
            self.assertIsNone(search(['.#.'],(0,0),(0,2),m)['path'])
        for m,c in [('BFS',12),('A*',8),('UCS',8)]:
            self.assertEqual(search(g,(0,0),(0,4),m)['cost'],c)
    def test_demo(self):
        for m in CSP:
            _,times,s=simulate(self.d,solver=m)
            self.assertEqual(times,dict(A=16,B=12,C=8,D=16))
            a=s['assignments']
            self.assertEqual(len(set(a.values())),4)
            self.assertEqual(a['A'][1],1); self.assertEqual(a['D'][1],1)
            self.assertGreater(a['B'][1],1); self.assertEqual(a['C'][0],'R2')
            self.assertEqual(simulate(self.d,solver=m,limit=0)[2]['status'],'timeout')
            self.d['slots'][0]=15
            self.assertEqual(simulate(self.d,solver=m)[2]['status'],'infeasible')
            self.d['slots'][0]=16
    def test_availability(self):
        self.d['robots']['R2']=[2,3]
        self.assertEqual(simulate(self.d)[2]['status'],'infeasible')
    def test_unreachable(self):
        self.d['grid'][1]='#####'; self.d['grid'][0]='S#~~A'
        self.assertEqual(simulate(self.d)[2]['status'],'infeasible')
if __name__=='__main__': unittest.main()

