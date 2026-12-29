import unittest

from links.stats import summary


class SummaryTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(summary([]), {"human": 0, "bot": 0, "bot_share": 0})
