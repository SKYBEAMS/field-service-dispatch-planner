"""Replay a fictional compressor service call with verified dispatch facts."""
from decision_rules import REQUIRED_GATES, evaluate_eligibility, fact_gate
from ranking import CandidateFactors, rank_candidates


def candidate(engineer, qualified, available, drive):
    facts = dict.fromkeys(REQUIRED_GATES, True)
    facts.update(certificates=qualified, availability=available)
    gates = [fact_gate(name, value, "fictional dispatch record", name)
             for name, value in facts.items()]
    return CandidateFactors("Compressor inspection", engineer, evaluate_eligibility(gates),
                            critical_jobs_lost=0, remaining_eligible_job_count=0,
                            additional_drive_minutes=drive, overtime_minutes=0,
                            added_waiting_minutes=0, preference_mismatch=False)


def inspection_plan(specialist_available):
    eligible, _ = rank_candidates([
        candidate("River", False, True, 4),
        candidate("Jules", True, specialist_available, 18),
    ])
    if not eligible:
        return {"engineer": None, "drive_minutes": 0}
    selected = eligible[0]
    return {"engineer": selected.engineer_id, "drive_minutes": selected.additional_drive_minutes}


def replay(specialist_available):
    return inspection_plan(specialist_available)["engineer"] or "Held"


if __name__ == "__main__":
    print("08:00 | Specialist unavailable |", replay(False))
    print("09:15 | Specialist available   |", replay(True))
