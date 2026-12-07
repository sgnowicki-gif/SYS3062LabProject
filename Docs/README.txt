Repo for SYS 3062 Lab Project
------------------------------
Sebastian Nowicki & Pearce Buckley
-----------------------------------

This repository contains the code and documentation for our SYS 3062 final lab project.

Discrete-event simulation of passenger check-in (bag check) and TSA security at
Charlottesville-Albemarle Airport (CHO). Only Python 3.8+ is needed (standard library).

Layout
    Docs/                   Assumptions, agent rules, data documentation, system diagram, tests doc
    Code/DataCollection/    Input-data work (distribution fitting)
    Code/Model/             The simulation model
        params.py           All parameters, each tagged with its assumption ID
        distributions.py    Random variates: arrivals, bag check, security (A2, A9-A11)
        entities.py         Passenger and Station records
        routing.py          Pure routing rules + lane-2 open/close policy (A2-A6)
        simulation.py       Event loop for one operating day (A1, A7, A8, A12)
        metrics.py          Per-day performance measures
    Code/Experiment/        Experiment scripts
        scenarios.py        Named scenarios: baseline, busy day, third bag server (see Docs/Scenarios.txt)
        run_experiment.py   20 replications of every scenario side by side, mean +/- 95% CI
    Tests/                  Verification tests (see Docs/Tests.txt)

How to run (from the repo root)
    python Code/Experiment/run_experiment.py
    python Code/Experiment/run_experiment.py --scenario busy
    python Code/Experiment/run_experiment.py --reps 20 --seed 3062 --csv baseline.csv
    python -m unittest discover -s Tests -v
