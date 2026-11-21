"""Fictional booked service day. All times are minutes after midnight."""
from decision_rules import REQUIRED_GATES, evaluate_eligibility, fact_gate
from ranking import CandidateFactors, rank_candidates

CREW = {"Morgan": ("Service", 0), "Avery": ("Service", 2), "Sam": ("Service", 4),
        "River": ("Service", 6), "Jules": ("Cooling", 3), "Ellis": ("Service", 8)}
SITES = ["North quay", "Union market", "Orchard hall", "East works", "Cedar mill",
         "Park house", "Lake depot", "West yard", "Pier nine", "Crown court"]
SERVICES = [("Cooling", "Compressor inspection"), ("Controls", "Panel calibration"),
            ("Service", "Pump service"), ("Service", "Valve inspection"), ("Service", "Filter service")]


def schedule(jules=False, river=False):
    routes = {name: (450, zone) for name, (_, zone) in CREW.items()}
    jobs = []
    for wave in range(6):
        start = 480 + wave * 90
        for offset, (skill, task) in enumerate(SERVICES):
            number = wave * 5 + offset
            site = (wave * 3 + offset * 2) % len(SITES)
            job = dict(id=f"FS-{101 + number}", site=SITES[site], task=task, skill=skill,
                       start=start, end=start + 50, engineer=None, drive=0)
            candidates = []
            qualified_today = False
            for name, (base_skill, _) in CREW.items():
                free, location = routes[name]
                drive = 4 + 2 * abs(site - location)
                available = name != "Jules" or jules
                certified = skill == base_skill or (river and name == "River" and skill == "Controls")
                qualified_today |= available and certified
                facts = dict.fromkeys(REQUIRED_GATES, True)
                facts.update(availability=available, certificates=certified, overlap=free <= start,
                             arrival=free + drive <= start, daily_limit=job["end"] <= 1020)
                gates = [fact_gate(k, v, "Fictional service day", k) for k, v in facts.items()]
                candidates.append(CandidateFactors(job["id"], name, evaluate_eligibility(gates),
                    0, 0, drive, 0, 0, False))
            ranked, _ = rank_candidates(candidates)
            if ranked:
                winner = ranked[0]
                job.update(engineer=winner.engineer_id, drive=winner.additional_drive_minutes)
                routes[winner.engineer_id] = (job["end"], site)
            else:
                job["reason"] = ("No open appointment slot" if qualified_today else
                                 "Cooling specialist off shift" if skill == "Cooling" else
                                 "Controls certificate needed")
            jobs.append(job)
    return {"jobs": jobs, "crew": list(CREW), "jules": jules, "river": river}
