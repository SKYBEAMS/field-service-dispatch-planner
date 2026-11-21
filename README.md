# Field Service Dispatch Planner

A Python decision engine for field dispatch. It checks who can take a job, records why a technician was excluded, and ranks the eligible candidates.

[**Run the scheduler in your browser**](https://skybeams.github.io/field-service-dispatch-planner/)

The initial report holds the inspection. Set Jules’s availability to **Available** and select **Rerun plan** to see who gets the call and how much travel it adds.

[![Open the live dispatcher report. One inspection is assigned to Jules with 18 minutes of travel.](dispatcher-report.jpg)](https://skybeams.github.io/field-service-dispatch-planner/)

## Run the replay locally

With Python 3.10 or newer, run these commands from the repository root. Both use the standard library.

```sh
python demo.py
python -m unittest -v
```

## Follow one decision

A technician four minutes away has an open slot but lacks the qualification for a compressor inspection. The qualified specialist is eighteen minutes away. Change the specialist's availability in the replay and follow the result through the code.

| Component | What to inspect |
| --- | --- |
| [Service call replay](demo.py) | Two fictional technicians, one job, and a change in availability. |
| [Eligibility checks](decision_rules.py) | Each required check carries a result, reason, and source. Missing evidence goes to review. |
| [Candidate ranking](ranking.py) | The engine rechecks eligibility before comparing travel, overtime, and other scheduling factors. |
| [Replay tests](test_demo.py) | The job stays on hold when availability is unknown and goes to the specialist once availability is confirmed. |

This portfolio example extracts the eligibility and ranking components from a larger scheduling project. The replay supplies fictional records and assumes the other required checks have passed.

Built by Kyle Spivey.
