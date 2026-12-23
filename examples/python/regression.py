import unittest
from target import ships_free


class InclusiveThreshold(unittest.TestCase):
    def test_exact_threshold(self):
        self.assertTrue(ships_free(50))
