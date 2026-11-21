"""Fictional booked service day. All times are minutes after midnight."""
from datetime import date
from decision_rules import REQUIRED_GATES, evaluate_eligibility, fact_gate
from ranking import CandidateFactors, rank_candidates

CREW = {"Morgan": ("Service", 0), "Avery": ("Service", 2), "Sam": ("Service", 4),
        "River": ("Service", 6), "Jules": ("Cooling", 3), "Ellis": ("Service", 8)}
SITES = ["North quay", "Union market", "Orchard hall", "East works", "Cedar mill",
         "Park house", "Lake depot", "West yard", "Pier nine", "Crown court"]
SERVICES = [("Cooling", "Compressor inspection"), ("Controls", "Panel calibration"),
            ("Service", "Pump service"), ("Service", "Valve inspection"), ("Service", "Filter service")]


DEFAULTS = {"assignment": "nearest", "max_calls": 6, "travel_limit": 30, "shift_end": 1020}
OPTIONS = {"assignment": ("nearest", "balanced"), "max_calls": (3, 4, 5, 6),
           "travel_limit": (8, 15, 30), "shift_end": (900, 960, 1020)}


def sample_day():
    jobs = []
    for wave in range(6):
        for offset, (skill, task) in enumerate(SERVICES):
            jobs.append(dict(id=f"FS-{101 + wave * 5 + offset}", task=task, skill=skill,
                             site=SITES[(wave * 3 + offset * 2) % len(SITES)],
                             start=480 + wave * 90, end=530 + wave * 90))
    return dict(date="2026-06-15", jules=False, river=False, jobs=jobs)


def validate_snapshot(data):
    date.fromisoformat(data["date"])
    if any(type(data[k]) is not bool for k in ("jules", "river")):
        raise ValueError("Crew facts must be true or false.")
    jobs = data["jobs"]
    if not isinstance(jobs, list) or len(jobs) > 200:
        raise ValueError("Supply a list of up to 200 appointments.")
    ids = set()
    for job in jobs:
        if any(not isinstance(job[k], str) or not 1 <= len(job[k].strip()) <= 100
               for k in ("id", "task")) or job["id"] in ids:
            raise ValueError("Each job needs a unique ID and a task.")
        ids.add(job["id"])
        if job["site"] not in SITES or job["skill"] not in {"Service", "Controls", "Cooling"}:
            raise ValueError("Use a site and skill from the example snapshot.")
        if any(type(job[k]) is not int for k in ("start", "end")) or not 0 <= job["start"] < job["end"] <= 1440:
            raise ValueError("Job times must be minutes within one day.")


def schedule(jules=False, river=False, rules=None, snapshot=None):
    data = sample_day() if snapshot is None else snapshot
    validate_snapshot(data)
    policy = DEFAULTS if rules is None else rules
    if set(policy) != set(OPTIONS) or any(policy[k] not in opts for k, opts in OPTIONS.items()):
        raise ValueError("Unsupported planning rule.")
    routes = {name: (450, zone) for name, (_, zone) in CREW.items()}
    loads = dict.fromkeys(CREW, 0)
    jobs = []
    for booking in sorted(data["jobs"], key=lambda j: j["start"]):
        job = {k: booking[k] for k in ("id","task","site","skill","start","end")}
        site = SITES.index(job["site"])
        candidates, reasons = [], set()
        for name, (skill, _) in CREW.items():
            free, location = routes[name]
            drive = 4 + 2 * abs(site - location)
            if skill != job["skill"] and not (river and name == "River" and job["skill"] == "Controls"):
                continue
            checks = {
                "availability": (name != "Jules" or jules, "Specialist off shift"),
                "daily_limit": (loads[name] < policy["max_calls"], "Daily call cap"),
                "overtime": (job["end"] <= policy["shift_end"], "After shift end"),
                "travel": (drive <= policy["travel_limit"], "Travel limit"),
                "arrival": (free + drive <= job["start"], "Cannot arrive in time"),
                "overlap": (free <= job["start"], "Overlapping appointment"),
            }
            facts = dict.fromkeys(REQUIRED_GATES, True)
            for gate, (passed, reason) in checks.items():
                facts[gate] = passed
                if not passed:
                    reasons.add(reason)
            gates = [fact_gate(k, v, "Dispatch snapshot", k) for k, v in facts.items()]
            candidates.append(CandidateFactors(job["id"], name, evaluate_eligibility(gates),
                                               0, 0, drive, 0, 0, False))
        ranked, _ = rank_candidates(candidates)
        if ranked:
            winner = min(ranked, key=lambda c: loads[c.engineer_id]) if policy["assignment"] == "balanced" else ranked[0]
            job.update(engineer=winner.engineer_id, drive=winner.additional_drive_minutes)
            routes[winner.engineer_id] = (job["end"], site)
            loads[winner.engineer_id] += 1
        else:
            job.update(engineer=None, drive=0, reason=" · ".join(sorted(reasons)) or "Certificate needed")
        jobs.append(job)
    return {"jobs": jobs, "crew": list(CREW), "date": data["date"]}
