Repo for SYS 3062 Lab Project
------------------------------
Sebastian Nowicki & Pearce Buckley
-----------------------------------

This repository contains the code and documentation for our SYS 3062 final lab project.

Discrete-event simulation of passenger check-in (bag check) and TSA security at
Charlottesville-Albemarle Airport (CHO). Only Python 3.8+ is needed (standard library).

Project documents (Docs/)
    SYS3062_Project.pdf     1. Model diagram
    Assumptions.txt         2. Assumption document (A1-A15, measures, parameters)
    Architecture.txt        3. Software architecture specification
    Tests.txt               4. Test specification
    Analysis.txt            5. Analysis specification
    Agent.txt               6. LLM coding agent instructions
    Scenarios.txt           7. Scenario description (+ results)
    Data Collection_Documentation.pdf   Input data and distribution fitting

Code layout (details in Docs/Architecture.txt)
    Code/Model/             The simulation model
        params.py           Configuration file: every parameter, tagged with its assumption ID
        distributions.py    Random variates: arrivals, bag check, security (A2, A9-A11, A13)
        entities.py         Passenger and Station records
        routing.py          Pure routing rules + lane-2 / server-3 open/close policies (A2-A6, A14, A15)
        simulation.py       Event loop for one operating day (A1, A7, A8, A12)
        metrics.py          Per-day performance measures
    Code/Experiment/
        main.py             Runs ONE configuration: 20 replications, mean +/- 95% CI
        scenario.py         Runs main.py across every scenario, side by side
    Code/DataCollection/    Input-data work (distribution fitting)
    Tests/                  Verification tests (see Docs/Tests.txt)

How to run (from the repo root)
    python Code/Experiment/scenario.py                                  # all scenarios
    python Code/Experiment/main.py                                      # baseline only
    python Code/Experiment/main.py --arrival-multiplier 1.5 --bag-servers 3
    python Code/Experiment/main.py --arrival-multiplier 1.5 --bag-servers 3 --on-demand
    python Code/Experiment/scenario.py --csv all_results.csv
    python -m unittest discover -s Tests -v
