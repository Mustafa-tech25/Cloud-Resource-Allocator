import unittest
from os_extra import *

class Tests(unittest.TestCase):
    def test_extra(self):
        self.assertEqual(len(dining_philosophers()), 10)
        self.assertEqual(len(readers_writers()), 10)
        self.assertEqual(allocate_file([2], 4)["Blocks"], [3,4,5,6])
        self.assertEqual(allocate_file([1], 3, "Linked")["Blocks"], [0,2,3])
        self.assertEqual(allocate_file([], 2, "Indexed")["Blocks"], [1,2])
        curve = fault_curve([1,2,3,4,1,2,5,1,2,3,4,5], 4, "FIFO")
        self.assertEqual(curve[2:], [9,10])
        self.assertEqual(history("Completed"), ["New","Ready","Running","Terminated"])

if __name__ == "__main__":
    unittest.main()
