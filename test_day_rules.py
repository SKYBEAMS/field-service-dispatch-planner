import json
import unittest
from pathlib import Path

from day_plan import DEFAULTS, OPTIONS, sample_day, schedule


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

    def test_whole_day_goals_on_the_same_bookings(self):
        def run(mode):
            jobs = schedule(True, True, {"assignment": mode, "travel_limit": 15})["jobs"]
            return sum(bool(j["engineer"]) for j in jobs), sum(j["drive"] for j in jobs)
        self.assertEqual(run("nearest"), (27, 232))
        self.assertEqual(run("coverage"), (28, 256))
        self.assertEqual(run("fuel"), (28, 232))
        self.assertEqual(run("fuel"), run("fuel"))

    def test_equal_start_times_ignore_import_order(self):
        day = sample_day()
        jobs = day["jobs"].copy()
        # Swap FS-107 and FS-110, both booked for 09:30.
        jobs[6], jobs[9] = jobs[9], jobs[6]
        for mode in OPTIONS["assignment"]:
            rules = {"assignment": mode, "travel_limit": 15}
            expected = schedule(True, True, rules, day)
            for order, rows in (("swap", jobs), ("reverse", day["jobs"][::-1])):
                with self.subTest(mode=mode, order=order):
                    self.assertEqual(schedule(True, True, rules, dict(day, jobs=rows)), expected)

    def test_equal_start_competition_uses_booking_id(self):
        day = sample_day()
        # Jules is the only cooling specialist. Only one of these jobs fits.
        appointment = day["jobs"][0]
        day["jobs"] = [dict(appointment, id=key) for key in ("B", "A")]
        jobs = schedule(True, True, snapshot=day)["jobs"]
        self.assertEqual([(j["id"], j["engineer"]) for j in jobs], [("A", "Jules"), ("B", None)])
        self.assertEqual([j["id"] for j in day["jobs"]], ["B", "A"])

    def test_named_exception_only_relaxes_experience(self):
        day = {"date": "2026-06-16", "river": False, "jules": False, "jobs": [
            {"id": "A", "task": "Panel rebuild", "skill": "Controls", "site": "Lake depot",
             "start": 480, "end": 530, "tough": True}]}
        rules = {"assignment": "fuel", "tough_year": 3, "exceptions": ["River"]}
        def first(verified, **overrides):
            return schedule(False, verified, {**rules, **overrides}, day)["jobs"][0]
        self.assertIsNone(first(True, exceptions=["Morgan"])["engineer"])
        self.assertIsNone(first(False)["engineer"])
        self.assertTrue(first(True)["exception_used"])
        self.assertEqual(first(True)["engineer"], "River")
        day["jobs"][0]["end"] = 1100
        self.assertIsNone(first(True)["engineer"])

    def test_old_snapshots_and_saved_policies(self):
        day = sample_day()
        for job in day["jobs"]:
            job.pop("tough")
        old_rules = {k: DEFAULTS[k] for k in ("assignment", "max_calls", "travel_limit", "shift_end")}
        self.assertEqual(schedule(True, True, old_rules, day), schedule(True, True, snapshot=day))
        self.assertFalse(any(j["tough"] for j in schedule(snapshot=day)["jobs"]))
        with self.assertRaises(ValueError):
            schedule(rules={"exceptions": ["Unlisted"]})
        day["jobs"][0]["tough"] = "false"
        with self.assertRaises(ValueError):
            schedule(snapshot=day)
