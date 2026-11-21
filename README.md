# Field Service Dispatch Planner

[**Open the live Python dispatch board**](https://skybeams.github.io/field-service-dispatch-planner/)

[![Open the 30-job dispatch board](day-board.jpg)](https://skybeams.github.io/field-service-dispatch-planner/)

Review 30 booked appointments across six technicians. Bring Jules on shift or verify River’s controls certificate, rerun the day and inspect the changed assignments.

The browser runs [the day planner](day_plan.py) in Python. It checks availability, skill, travel time and overlapping appointments, then calls the shared [eligibility](decision_rules.py) and [ranking](ranking.py) modules. This fictional scenario uses fixed booking times, estimated travel between site zones and pre-cleared values for the other gates. It uses a greedy assignment in booking order.

The original [single-call replay](demo.py) is available locally. Run the checks with `python -m unittest -v`.

Built by Kyle Spivey.
