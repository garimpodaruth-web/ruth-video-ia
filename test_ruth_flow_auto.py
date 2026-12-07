import unittest
from datetime import timedelta
from ruth_flow_auto import budget,EXPIRY,prepare

class FlowTests(unittest.TestCase):
    def test_budget(self):
        now=EXPIRY-timedelta(days=1)
        self.assertTrue(budget(now,193,6,0,0,True))
        for args in [(193,7,0,0,True),(70,6,0,0,True),(193,6,1,0,True),(193,6,0,121,True),(193,6,0,0,False)]:
            self.assertFalse(budget(now,*args))
        self.assertFalse(budget(EXPIRY,193,6,0,0,True))
    def test_unreviewed(self):
        with self.assertRaises(ValueError):
            prepare({"visual_status":"inconclusivo"})
