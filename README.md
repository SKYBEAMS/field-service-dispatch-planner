# Field Service Dispatch Planner

[**Open the live Python dispatch board**](https://skybeams.github.io/field-service-dispatch-planner/)

[![Open the 30-job dispatch board](day-board.jpg)](https://skybeams.github.io/field-service-dispatch-planner/)

Dispatch 30 booked customer calls across six technicians. Bring Jules on shift, verify River’s controls certificate and rerun. Open any ticket to see who took it and why a tough-job exception applied.

Bookings are processed by start time, then by unique booking ID in ascending text order. Reordering the same rows in an import leaves assignments, held calls and estimated drive time unchanged.

## Try the operating choices

With both crew corrections applied, open **Operating rules** and set **Maximum drive per call** to **15 minutes**. Rerun after each choice.

| Planning goal | Customers served | Estimated drive |
| --- | ---: | ---: |
| Nearest technician | 27 | 232 min |
| Serve the most customers | 28 | 256 min |
| Save fuel at equal coverage | 28 | 232 min |

Each appointment in this fixture represents one customer. Coverage and fuel goals compare the same set of complete plans. Both favor more calls placed. Coverage then favors an even workload. Fuel favors less driving, measured in estimated minutes between site zones, including the first outbound leg. The search compares bounded alternatives and two greedy baselines. It does not certify a global optimum or measure fuel consumption.

Try **Tough jobs require → Year 3 or higher**, select an individual under **Experience exceptions**, and rerun. Every exception used is marked on its ticket. The approval only covers the dispatcher’s experience threshold for bookings marked `"tough": true`. The technician still needs the right skill, availability, travel time and spare capacity. Earlier snapshots without the flag are treated as ordinary bookings.

Choose **Save as defaults** after a run to keep the operating rules and named roster in this browser. A new [daily snapshot](example-snapshot.json) supplies its own bookings and crew corrections. **Clear defaults** removes the saved policy.

## What carried over from the original report

| Decision | Public board |
| --- | --- |
| Resolve eligibility before assigning work | The Python planner checks skill or verified specialist qualification, shift availability, tough-job policy, shift end, daily cap, journey feasibility and overlap. Held calls show the blocker. |
| Protect coverage before comparing travel | The two day-wide goals compare placed calls before drive time. The original also protected emergencies, leaks, due dates and customer commitments. This fixture contains fixed appointments. |
| Approve exceptions narrowly | The original required a specific engineer/job approval for restricted-site work. Here the dispatcher can save a named roster for a distinct general tough-job experience rule. |
| Prefer employees at equal coverage | The original weighed contractor use before travel. The six-person public roster contains employees only. |
| Hold unresolved hazards and working-time facts | The original evaluated hazard clearance, ticket expiry, last finish/rest, continuous duty and dated overtime consent. This fictional snapshot supplies no such records. Those gates are assumed cleared here. |

The [day planner](day_plan.py) runs directly in Python in the browser. The original public [single-call replay](demo.py) also exercises the shared [ranking](ranking.py) module. Run the checks with `python -m unittest -v`.

Built by Kyle Spivey.
