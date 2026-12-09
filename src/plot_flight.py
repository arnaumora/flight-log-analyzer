"""Plot commanded vs measured roll of an ALFA flight with the failure instant marked.

Usage (host, PowerShell):
    python src/plot_flight.py <flight_folder> [--expected-before S --expected-after S]

The flight folder holds the processed ALFA CSVs. Their file names start with the
folder name, e.g. <folder>/<folder>-mavros-nav_info-roll.csv.
"""

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # write files only, no window
import matplotlib.pyplot as plt
import pandas as pd

NS_PER_S = 1e9
TOLERANCE_S = 0.5
DOCS_DIR = Path(__file__).resolve().parent.parent / "docs"


def load_csv(flight_dir: Path, suffix: str) -> pd.DataFrame:
    path = flight_dir / f"{flight_dir.name}-{suffix}.csv"
    if not path.is_file():
        sys.exit(f"ERROR: file not found: {path}")
    return pd.read_csv(path)


def compute_failure_time_ns(engines: pd.DataFrame) -> int:
    """Failure instant = first timestamp of failure_status-engines.

    Theory (checked here, not assumed): the topic is only published once the
    failure starts, so every row has field.data == 1.
    """
    if engines.empty:
        sys.exit("ERROR: failure_status-engines has no rows")
    if not (engines["field.data"] == 1).all():
        sys.exit("ERROR: failure_status-engines has field.data != 1; the theory does not hold")
    if not engines["%time"].is_monotonic_increasing:
        sys.exit("ERROR: failure_status-engines timestamps are not increasing")
    return int(engines["%time"].iloc[0])


def check_expected(label: str, computed: float, expected: float | None) -> None:
    if expected is None:
        return
    diff = computed - expected
    if abs(diff) > TOLERANCE_S:
        print(f"WARNING: {label} differs from the official table by {diff:+.2f} s "
              f"(computed {computed:.2f}, expected {expected:.2f}, tolerance {TOLERANCE_S} s)")
    else:
        print(f"OK: {label} within {TOLERANCE_S} s of the official table ({diff:+.2f} s)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("flight_dir", type=Path, help="folder with the processed ALFA CSVs of one flight")
    parser.add_argument("--expected-before", type=float, help="official time before failure, s")
    parser.add_argument("--expected-after", type=float, help="official time after failure, s")
    args = parser.parse_args()

    flight_dir = args.flight_dir.resolve()
    if not flight_dir.is_dir():
        sys.exit(f"ERROR: not a folder: {flight_dir}")

    roll = load_csv(flight_dir, "mavros-nav_info-roll")
    engines = load_csv(flight_dir, "failure_status-engines")

    cols = ["%time", "field.commanded", "field.measured"]
    if roll[cols].isna().any().any():
        sys.exit("ERROR: roll CSV has missing values")
    if not roll["%time"].is_monotonic_increasing:
        sys.exit("ERROR: roll timestamps are not increasing")

    t0_ns = int(roll["%time"].iloc[0])
    t_end_ns = int(roll["%time"].iloc[-1])
    t_fail_ns = compute_failure_time_ns(engines)

    before_s = (t_fail_ns - t0_ns) / NS_PER_S
    after_s = (t_end_ns - t_fail_ns) / NS_PER_S
    print(f"Before failure: {before_s:.3f} s")
    print(f"After failure:  {after_s:.3f} s")
    print(f"Total:          {before_s + after_s:.3f} s")
    check_expected("before", before_s, args.expected_before)
    check_expected("after", after_s, args.expected_after)

    t_s = (roll["%time"] - t0_ns) / NS_PER_S

    fig, ax = plt.subplots(figsize=(10, 5), dpi=150)
    ax.plot(t_s, roll["field.commanded"], color="#E69F00", linestyle="--", linewidth=1.5,
            label="Commanded roll")
    ax.plot(t_s, roll["field.measured"], color="#0072B2", linestyle="-", linewidth=1.5,
            label="Measured roll")
    ax.axvline(before_s, color="#444444", linestyle=":", linewidth=1.5,
               label=f"Engine failure (t = {before_s:.1f} s)")
    ax.set_xlabel("Time since start of flight (s)")
    ax.set_ylabel("Roll angle (deg)")
    ax.set_title(f"Roll: commanded vs measured\n{flight_dir.name}")
    ax.grid(alpha=0.25)
    ax.legend(loc="best")
    fig.tight_layout()

    DOCS_DIR.mkdir(exist_ok=True)
    out_path = DOCS_DIR / f"{flight_dir.name}-roll.png"
    fig.savefig(out_path)
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
