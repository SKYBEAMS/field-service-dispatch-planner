"""Fictional booked service day. All times are minutes after midnight."""
from datetime import date
from decision_rules import REQUIRED_GATES, evaluate_eligibility, fact_gate
from typing import NamedTuple

CREW = {"Morgan": ("Service", 0), "Avery": ("Service", 2), "Sam": ("Service", 4),
        "River": ("Service", 6), "Jules": ("Cooling", 3), "Ellis": ("Service", 8)}
SITES = ["North quay", "Union market", "Orchard hall", "East works", "Cedar mill",
         "Park house", "Lake depot", "West yard", "Pier nine", "Crown court"]
SERVICES = [("Cooling", "Compressor inspection"), ("Controls", "Panel calibration"),
            ("Service", "Pump service"), ("Service", "Valve inspection"), ("Service", "Filter service")]


YEARS = {"Morgan": 1, "Avery": 2, "Sam": 3, "River": 2, "Jules": 3, "Ellis": 1}
DEFAULTS = {"assignment": "nearest", "max_calls": 6, "travel_limit": 30, "shift_end": 1020,
            "tough_year": 2, "exceptions": ()}
OPTIONS = {"assignment": ("nearest", "balanced", "fuel", "coverage"), "max_calls": (3, 4, 5, 6),
           "travel_limit": (8, 15, 30), "shift_end": (900, 960, 1020), "tough_year": (1, 2, 3)}


def sample_day():
    jobs = []
    for wave in range(6):
        for offset, (skill, task) in enumerate(SERVICES):
            jobs.append(dict(id=f"FS-{101 + wave * 5 + offset}", task=task, skill=skill,
                             tough=offset == 2, site=SITES[(wave * 3 + offset * 2) % len(SITES)],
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
        if type(job.get("tough", False)) is not bool:
            raise ValueError("The tough flag must be true or false.")
        if job["site"] not in SITES or job["skill"] not in {"Service", "Controls", "Cooling"}:
            raise ValueError("Use a site and skill from the example snapshot.")
        if any(type(job[k]) is not int for k in ("start", "end")) or not 0 <= job["start"] < job["end"] <= 1440:
            raise ValueError("Job times must be minutes within one day.")


class Route(NamedTuple):
    finish: int
    location: int
    calls: int


class Plan(NamedTuple):
    routes: tuple
    assigned: int
    travel: int
    choices: tuple


def operating_policy(rules):
    if rules is None:
        return DEFAULTS
    if not isinstance(rules, dict) or rules.keys() - DEFAULTS.keys():
        raise ValueError("Unknown planning rule.")
    policy = {**DEFAULTS, **rules}
    for key, options in OPTIONS.items():
        if type(policy[key]) is not type(options[0]) or policy[key] not in options:
            raise ValueError("Unsupported planning rule.")
    names = policy["exceptions"]
    if not isinstance(names, (tuple, list)) or any(not isinstance(n, str) or n not in CREW for n in names):
        raise ValueError("Choose exception holders from the crew roster.")
    return policy


def qualification(job, name, policy, jules, river):
    skill = CREW[name][0]
    certified = skill == job["skill"] or (name == "River" and river and job["skill"] == "Controls")
    if not certified:
        return "Certificate needed"
    checks = {
        "availability": (name != "Jules" or jules, "Specialist off shift"),
        "experience": (not job.get("tough") or YEARS[name] >= policy["tough_year"]
                       or name in policy["exceptions"], f"Tough job requires year {policy['tough_year']}+ or approval"),
        "overtime": (job["end"] <= policy["shift_end"], "After shift end"),
    }
    facts = dict.fromkeys(REQUIRED_GATES, True)
    facts.update({k: passed for k, (passed, _) in checks.items()})
    result = evaluate_eligibility([fact_gate(k, v, "Day snapshot", k) for k, v in facts.items()])
    for gate in result.gates:
        if gate.status.value != "pass":
            return checks[gate.name][1]
    return None


def leg(route, site, job, policy):
    drive = 4 + 2 * abs(site - route.location)
    if route.calls >= policy["max_calls"]:
        return drive, "Daily call cap"
    if drive > policy["travel_limit"]:
        return drive, "Travel limit"
    if route.finish > job["start"]:
        return drive, "Overlapping appointment"
    if route.finish + drive > job["start"]:
        return drive, "Cannot arrive in time"
    return drive, None


def score(plan, objective):
    spread = sum(r.calls ** 2 for r in plan.routes)
    if objective == "coverage":
        return -plan.assigned, spread, plan.travel
    return -plan.assigned, plan.travel, spread


def extend(plan, job, site, eligible, policy):
    for index in eligible:
        route = plan.routes[index]
        drive, reason = leg(route, site, job, policy)
        if reason is None:
            next_route = Route(job["end"], site, route.calls + 1)
            routes = plan.routes[:index] + (next_route,) + plan.routes[index + 1:]
            yield Plan(routes, plan.assigned + 1, plan.travel + drive, plan.choices + (index,))


def search(initial, work, policy, mode):
    frontier = [initial]
    lookahead = mode in ("coverage", "fuel")
    for job, site, eligible in work:
        states = {}
        for plan in frontier:
            options = list(extend(plan, job, site, eligible, policy))
            if lookahead or not options:
                options.append(plan._replace(choices=plan.choices + (-1,)))
            for candidate in options:
                previous = states.get(candidate.routes)
                if previous is None or candidate.travel < previous.travel:
                    states[candidate.routes] = candidate
        if lookahead:
            frontier = sorted(states.values(), key=lambda p: score(p, mode))[:24]
        else:
            def local_key(p):
                index = p.choices[-1]
                load = p.routes[index].calls if mode == "balanced" else 0
                return load, p.travel, tuple(CREW)[index]
            frontier = [min(states.values(), key=local_key)]
    return frontier


def schedule(jules=False, river=False, rules=None, snapshot=None):
    data = sample_day() if snapshot is None else snapshot
    validate_snapshot(data)
    policy = operating_policy(rules)
    names = tuple(CREW)
    initial = Plan(tuple(Route(450, zone, 0) for _, zone in CREW.values()), 0, 0, ())
    work, blockers = [], []
    # Equal-time calls must enter the search in the same order on every import.
    for booking in sorted(data["jobs"], key=lambda j: (j["start"], j["id"])):
        reasons = [qualification(booking, n, policy, jules, river) for n in names]
        eligible = [i for i, reason in enumerate(reasons) if reason is None]
        work.append((booking, SITES.index(booking["site"]), eligible))
        blockers.append(set(reasons) - {None, "Certificate needed"})

    objective = policy["assignment"]
    modes = ("coverage", "fuel", "nearest", "balanced") if objective in ("coverage", "fuel") else (objective,)
    alternatives = [p for mode in modes for p in search(initial, work, policy, mode)]
    selected = min(alternatives, key=lambda p: score(p, objective))
    routes = list(initial.routes)
    result = []
    for (booking, site, eligible), index, reasons in zip(work, selected.choices, blockers):
        job = {k: booking[k] for k in ("id", "task", "site", "skill", "start", "end")}
        job.update(tough=booking.get("tough", False), engineer=None, drive=0)
        if index < 0:
            for i in eligible:
                _, reason = leg(routes[i], site, booking, policy)
                if reason is None:
                    reasons = {"Capacity reserved for another booking"}
                    break
                reasons.add(reason)
            job["reason"] = " · ".join(sorted(reasons)) or "Certificate needed"
        else:
            name, route = names[index], routes[index]
            drive, _ = leg(route, site, booking, policy)
            job.update(engineer=name, drive=drive, exception_used=job["tough"] and YEARS[name] < policy["tough_year"])
            routes[index] = Route(booking["end"], site, route.calls + 1)
        result.append(job)
    return {"jobs": result, "crew": list(names), "years": YEARS, "date": data["date"]}
