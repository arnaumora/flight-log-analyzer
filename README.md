# flight-log-analyzer

AI-assisted UAV flight log analyzer. A learning project by an aerospace engineering student (avionics and control).

**Idea:** deterministic rules detect fault events in flight logs, and an LLM writes a post-flight report as validated JSON with timestamped evidence. Results are measured against the real fault labels of the ALFA dataset. Core rule: the model proposes, the code decides.

**The LLM part is the plan and is not built yet.** What exists today is the data side: reading a flight, finding the fault instant, and checking it against the dataset's official numbers.

## Status

Week 1 of 8.

- Done: a script that reads one ALFA flight, computes the engine failure instant from the data, checks it against the dataset's official table (0.04 s difference on the flight below), and plots commanded vs measured roll with the failure marked. It has tests.
- Pending: rule-based fault detector, LLM report, evals.

![Commanded vs measured roll, engine failure marked](docs/carbonZ_2018-07-18-15-53-31_1_engine_failure-roll.png)

The figure is derived from ALFA data (see Data below).

## Setup and run (Windows PowerShell, from the repo root)

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Plot a flight. The argument is the folder of one flight's processed CSVs (see Data). The two optional values are the official before/after times from the ALFA table; the script prints a WARNING if its result differs from them by more than 0.5 s.

```powershell
.\.venv\Scripts\python.exe src\plot_flight.py "<path to flight folder>" --expected-before 116.3 --expected-after 16
```

The image is saved to `docs/<flight folder name>-roll.png`.

Run the tests (they use tiny synthetic CSVs, no ALFA data needed):

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Tested with Python 3.13 on Windows.

## Data

[ALFA dataset](https://theairlab.org/alfa-dataset/): Keipour, Mousaei, Scherer, "ALFA: A dataset for UAV fault and anomaly detection", International Journal of Robotics Research, 2021. https://doi.org/10.1177/0278364920966642

The data is not included in this repo. Download `processed.zip` (about 272 MB) from the record at https://doi.org/10.1184/R1/12707963 and extract it anywhere outside the repo. If the server answers 403, turn off your VPN. Inside there is one folder per flight under `processed/`. The script expects the folder of one flight, for example `carbonZ_2018-07-18-15-53-31_1_engine_failure`, which contains `...-mavros-nav_info-roll.csv` and `...-failure_status-engines.csv`.

License: the ALFA README states CC0; the figshare record states CC BY 4.0.
