import json
import unittest
from pathlib import Path

from day_plan import DEFAULTS, schedule


class DayRules(unittest.TestCase):
    def test_held_queue_tracks_crew_facts(self):
        for jules, river, expected in [(False, False, 12), (True, False, 6), (True, True, 0)]:
            jobs = schedule(jules, river)["jobs"]
            held = [j for j in jobs if j["engineer"] is None]
            self.assertEqual(len(held), expected)
            self.assertTrue(all(j["reason"] for j in held))

    def test_imported_day_obeys_combined_limits(self):
        day = json.loads(Path(__file__).with_name("example-snapshot.json").read_text())
        rules = dict(DEFAULTS, max_calls=3, travel_limit=8, shift_end=900)
        jobs = schedule(True, True, rules, day)["jobs"]
        placed = [j for j in jobs if j["engineer"]]
        self.assertTrue(0 < len(placed) < len(jobs))
        for name in {j["engineer"] for j in placed}:
            route = [j for j in placed if j["engineer"] == name]
            self.assertLessEqual(len(route), 3)
            self.assertTrue(all(j["drive"] <= 8 and j["end"] <= 900 for j in route))
            self.assertTrue(all(a["end"] + b["drive"] <= b["start"] for a, b in zip(route, route[1:])))

    def test_balancing_changes_assignments(self):
        nearest = schedule(True, True)["jobs"]
        balanced = schedule(True, True, dict(DEFAULTS, assignment="balanced"))["jobs"]
        self.assertNotEqual([j["engineer"] for j in nearest], [j["engineer"] for j in balanced])
        self.assertTrue(all(j["engineer"] == "River" for j in balanced if j["skill"] == "Controls"))
