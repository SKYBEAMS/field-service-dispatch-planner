import unittest
from demo import inspection_plan, replay


class DispatchReplay(unittest.TestCase):
    def test_open_slot_without_qualification(self):
        self.assertEqual(replay(False), "Held")

    def test_qualified_specialist_available(self):
        self.assertEqual(replay(True), "Jules")

    def test_unconfirmed_availability(self):
        self.assertEqual(replay(None), "Held")

    def test_report_travel_follows_the_assignment(self):
        for available in (False, None):
            self.assertEqual(inspection_plan(available), {"engineer": None, "drive_minutes": 0})
        self.assertEqual(inspection_plan(True), {"engineer": "Jules", "drive_minutes": 18})
