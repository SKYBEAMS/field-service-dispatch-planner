import unittest
from demo import replay


class DispatchReplay(unittest.TestCase):
    def test_open_slot_without_qualification(self):
        self.assertEqual(replay(False), "Held")

    def test_qualified_specialist_available(self):
        self.assertEqual(replay(True), "Jules")

    def test_unconfirmed_availability(self):
        self.assertEqual(replay(None), "Held")
