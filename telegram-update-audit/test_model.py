import unittest
from model import analyze


class ReplayTests(unittest.TestCase):
    def test_rules(self):
        self.assertEqual(analyze([]), [("Unique updates", 0), ("Extra deliveries", 0)])
        self.assertRaises(ValueError, analyze, [{"update_id": True}])
        self.assertEqual(analyze([{"update_id": i} for i in (104,101,101,105)]),
                         [("Unique updates", 3), ("Extra deliveries", 1),
                          ("Update 101", "2 deliveries"), ("Gap (inclusive)", "102 to 103")])
