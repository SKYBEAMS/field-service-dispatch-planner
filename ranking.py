"""Explainable, repeatable ordering of established factors.

The initial policy uses ordered factors instead of invented scalar weights.
Eligibility is enforced separately and cannot be offset by travel savings.
"""

from dataclasses import dataclass
from typing import Mapping, Sequence

from decision_rules import Eligibility, Status, evaluate_eligibility


def _counts(**values: int) -> None:
    if any(type(value) is not int or value < 0 for value in values.values()):
        raise ValueError("Counts and minutes must be nonnegative integers.")


def _unique(values: Sequence[str]) -> None:
    if any(not isinstance(v, str) or not v.strip() for v in values) or len(values) != len(set(values)):
        raise ValueError("Identifiers must be nonempty and unique.")


@dataclass(frozen=True)
class JobFactors:
    job_id: str
    emergency: bool
    due_today: bool
    latest_arrival_minute: int | None
    eligible_engineer_count: int
    working_days_waited: int
    high_priority_leak: bool = False
    controlled_leak: bool = False
    premier_or_booked: bool = False

    def __post_init__(self):
        _unique([self.job_id])
        if any(type(value) is not bool for value in (self.emergency, self.due_today, self.high_priority_leak,
                                                   self.controlled_leak, self.premier_or_booked)):
            raise ValueError("Urgency must be established before ranking.")
        _counts(eligible=self.eligible_engineer_count, waited=self.working_days_waited)
        if self.latest_arrival_minute is not None:
            _counts(latest=self.latest_arrival_minute)
            if self.latest_arrival_minute > 1439:
                raise ValueError("Arrival bound must be a minute of the planning day.")
        if self.emergency and self.latest_arrival_minute is None:
            raise ValueError("An emergency needs an established attendance deadline.")


def job_priority_key(job: JobFactors, *, due_first_seed: bool = False) -> tuple:
    """Current priorities; optionally retain the prior order as a search seed only."""
    protected = (not job.high_priority_leak, not job.premier_or_booked,
                 not job.controlled_leak, not job.due_today)
    if due_first_seed:
        protected = (not job.due_today,) + protected[:-1]
    return (
        not job.emergency, *protected,
        job.latest_arrival_minute if job.latest_arrival_minute is not None else 1440,
        job.eligible_engineer_count, -job.working_days_waited, job.job_id,
    )


def rank_jobs(jobs: Sequence[JobFactors]) -> tuple[tuple[JobFactors, ...], tuple[JobFactors, ...]]:
    """Return placeable ordering and explicitly retained zero-candidate jobs."""
    _unique([j.job_id for j in jobs])
    placeable = tuple(sorted((j for j in jobs if j.eligible_engineer_count), key=job_priority_key))
    unplaceable = tuple(sorted((j for j in jobs if not j.eligible_engineer_count), key=job_priority_key))
    return placeable, unplaceable


@dataclass(frozen=True)
class CandidateFactors:
    job_id: str
    engineer_id: str
    eligibility: Eligibility
    critical_jobs_lost: int
    remaining_eligible_job_count: int
    additional_drive_minutes: int
    overtime_minutes: int
    added_waiting_minutes: int
    preference_mismatch: bool
    readiness_units: int | None = None
    experience_mismatch: bool = False
    contractor: bool = False

    def __post_init__(self):
        _unique([self.job_id])
        _unique([self.engineer_id])
        _counts(lost=self.critical_jobs_lost, flexibility=self.remaining_eligible_job_count,
                drive=self.additional_drive_minutes, overtime=self.overtime_minutes,
                waiting=self.added_waiting_minutes)
        if type(self.preference_mismatch) is not bool:
            raise ValueError("Preference comparison must be an established boolean.")
        if self.readiness_units is not None and (type(self.readiness_units) is not int or not 10000 <= self.readiness_units <= 100000):
            raise ValueError("Experimental readiness must be a confirmed 1–10 score in fixed units.")
        if type(self.experience_mismatch) is not bool:
            raise ValueError("Experience comparison must be an established boolean.")
        if type(self.contractor) is not bool:
            raise ValueError("Employment comparison must be an established boolean.")


def candidate_priority_key(candidate: CandidateFactors) -> tuple:
    if candidate.readiness_units is not None:
        return (candidate.critical_jobs_lost, candidate.overtime_minutes > 0, candidate.contractor,
                candidate.readiness_units, candidate.remaining_eligible_job_count,
                candidate.additional_drive_minutes, candidate.overtime_minutes,
                candidate.added_waiting_minutes, candidate.preference_mismatch,
                candidate.experience_mismatch, candidate.engineer_id)
    return (
        candidate.critical_jobs_lost, candidate.overtime_minutes > 0, candidate.contractor,
        candidate.remaining_eligible_job_count, candidate.additional_drive_minutes,
        candidate.overtime_minutes, candidate.added_waiting_minutes,
        candidate.preference_mismatch, candidate.engineer_id,
    )


def rank_candidates(
    candidates: Sequence[CandidateFactors],
) -> tuple[tuple[CandidateFactors, ...], tuple[CandidateFactors, ...]]:
    """Keep failed/review candidates outside the ordered valid candidate list."""
    _unique([c.engineer_id for c in candidates])
    if len({c.job_id for c in candidates}) > 1:
        raise ValueError("Rank candidates for one job at a time.")
    # Re-evaluate the gates instead of trusting a caller-supplied summary status.
    valid, excluded = [], []
    for candidate in candidates:
        evaluated = evaluate_eligibility(candidate.eligibility.gates)
        if evaluated.status != candidate.eligibility.status:
            raise ValueError("Eligibility summary disagrees with its gate evidence.")
        (valid if evaluated.status == Status.PASS else excluded).append(candidate)
    return tuple(sorted(valid, key=candidate_priority_key)), tuple(sorted(excluded, key=lambda c: c.engineer_id))


def eligibility_counts(matrix: Mapping[str, Mapping[str, Eligibility]]) -> dict:
    """Measure known candidates; report uncertainty instead of treating it as zero."""
    jobs, engineers, unresolved = {}, {}, []
    for job_id, checks in sorted(matrix.items()):
        passed = []
        for engineer_id, eligibility in sorted(checks.items()):
            checked = evaluate_eligibility(eligibility.gates)
            if checked.status != eligibility.status:
                raise ValueError("Eligibility summary disagrees with its gate evidence.")
            if checked.status == Status.PASS:
                passed.append(engineer_id)
                engineers.setdefault(engineer_id, []).append(job_id)
            elif checked.status == Status.REVIEW:
                unresolved.append({"job_id": job_id, "engineer_id": engineer_id})
            engineers.setdefault(engineer_id, [])
        jobs[job_id] = passed
    return {"eligibleEngineers": jobs, "eligibleJobs": engineers, "unresolvedPairs": unresolved}


@dataclass(frozen=True)
class ScheduleMetrics:
    missed_emergencies: int
    missed_due_today: int
    assigned_jobs: int
    drive_minutes: int
    overtime_minutes: int
    waiting_minutes: int
    validation_complete: bool
    hard_violations: tuple[str, ...]
    missed_high_priority_leaks: int = 0
    contractor_service_minutes: int = 0
    missed_controlled_leaks: int = 0
    missed_premier_or_booked_jobs: int = 0
    controlled_leak_jobs: int = 0
    emergency_arrival_minutes: int = 0

    def __post_init__(self):
        _counts(missed_emergencies=self.missed_emergencies, missed_due_today=self.missed_due_today,
                assigned=self.assigned_jobs, drive=self.drive_minutes,
                overtime=self.overtime_minutes, waiting=self.waiting_minutes,
                leaks=self.missed_high_priority_leaks, contractor=self.contractor_service_minutes,
                controlled_leaks=self.missed_controlled_leaks, commitments=self.missed_premier_or_booked_jobs,
                controlled_leak_jobs=self.controlled_leak_jobs,
                emergency_arrival_minutes=self.emergency_arrival_minutes)


def schedule_quality_key(metrics: ScheduleMetrics) -> tuple[int, ...]:
    """Compare independently validated schedules; reject incomplete validation."""
    if metrics.validation_complete is not True or metrics.hard_violations:
        raise ValueError("Only fully validated schedules without hard violations can be compared.")
    # Protect promises before the new controlled-leak tier. Without controlled
    # leaks, retain the established comparison rather than reprioritizing a day.
    return (metrics.missed_emergencies, metrics.missed_high_priority_leaks,
            metrics.missed_premier_or_booked_jobs if metrics.controlled_leak_jobs else 0,
            metrics.missed_controlled_leaks, metrics.missed_due_today,
            -metrics.assigned_jobs, metrics.contractor_service_minutes,
            metrics.emergency_arrival_minutes, metrics.drive_minutes,
            metrics.overtime_minutes, metrics.waiting_minutes)
