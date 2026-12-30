import time
import unittest

from shop.prices import total


class YearReportTest(unittest.TestCase):
    """Slow: builds a whole year of orders."""

    def test_year(self):
        time.sleep(1)
        self.assertEqual(total([1] * 365), 365)
