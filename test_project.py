import unittest
from copy import deepcopy
from os_concepts import *
from lifecycle import settle_booking
from mock_data import *

class Tests(unittest.TestCase):
    def test_concepts(self):
        ref = [7,0,1,2,0,3,0,4,2,3,0,3,2]
        self.assertEqual([page_replacement(ref,3,p)[0] for p in ("FIFO","LRU","Optimal")], [10,9,7])
        d = [98,183,37,122,14,124,65,67]
        self.assertEqual([disk_schedule(d,53,p)[1] for p in ("FCFS","SSTF","SCAN","C-SCAN")], [640,236,331,382])
        self.assertEqual(detect_deadlock([0,0],[[1,0],[0,1]],[[0,1],[1,0]]), ["P0","P1"])
        self.assertEqual(len(producer_consumer()), 16)
        jobs = [("A",0,5,2),("B",1,3,1)]
        for p in ("FCFS","SJF","SRTF","Priority","Preemptive Priority","Round Robin"):
            self.assertEqual(len(simulate_cpu(jobs,p)[0]), 8)

    def test_settlement(self):
        for action, wallet, spent in (("complete",900,100),("cancel",1000,0)):
            c = {"billing":"Prepaid","wallet":900,"escrow":100}
            r = {"request_id":"R","status":"Approved","estimated_cost":100,"process":"P0","skill":RESOURCES[0],"hours":2,"rate":50}
            a = deepcopy(ALLOCATIONS)
            self.assertTrue(settle_booking(c,r,a,RESOURCES,[],action)[0])
            self.assertEqual((c["wallet"],c["escrow"],c.get("spent",0),a[0][0]), (wallet,0,spent,0))
            self.assertFalse(settle_booking(c,r,a,RESOURCES,[],action)[0])

if __name__ == "__main__":
    unittest.main()
