import unittest

from shop.cart import total


class TotalTest(unittest.TestCase):
    def test_total(self):
        self.assertEqual(total([{"price": 50, "qty": 3}]), 150)
