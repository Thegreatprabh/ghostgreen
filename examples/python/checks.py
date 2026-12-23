import unittest
from target import ships_free


class Shipping(unittest.TestCase):
    def test_below(self):
        self.assertFalse(ships_free(49))

    def test_above(self):
        self.assertTrue(ships_free(51))
