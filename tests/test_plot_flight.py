"""Tests for plot_flight.py using tiny synthetic CSVs (no ALFA data)."""

import pytest

import plot_flight

T0_NS = 1_000_000_000_000_000_000  # arbitrary flight start, ns since 1970
NS = 1_000_000_000


def make_flight(tmp_path, roll_times_s, engine_times_s, engine_values=None):
    """Create a flight folder with the two CSVs the script reads."""
    flight = tmp_path / "synthetic_flight"
    flight.mkdir()

    roll_lines = ["%time,field.commanded,field.measured"]
    for t in roll_times_s:
        roll_lines.append(f"{T0_NS + int(t * NS)},10.0,9.0")
    (flight / "synthetic_flight-mavros-nav_info-roll.csv").write_text("\n".join(roll_lines) + "\n")

    if engine_values is None:
        engine_values = [1] * len(engine_times_s)
    eng_lines = ["%time,field.data"]
    for t, v in zip(engine_times_s, engine_values):
        eng_lines.append(f"{T0_NS + int(t * NS)},{v}")
    (flight / "synthetic_flight-failure_status-engines.csv").write_text("\n".join(eng_lines) + "\n")
    return flight


def run_main(monkeypatch, tmp_path, flight, *extra_args):
    """Run the script's main() with the PNG redirected to tmp_path."""
    monkeypatch.setattr(plot_flight, "DOCS_DIR", tmp_path / "docs")
    monkeypatch.setattr("sys.argv", ["plot_flight.py", str(flight), *extra_args])
    plot_flight.main()


def test_before_and_after_times(tmp_path, monkeypatch, capsys):
    # Flight 0..10 s, failure published first at 6 s -> 6 s before, 4 s after.
    flight = make_flight(tmp_path, [0, 2, 4, 6, 8, 10], [6.0, 6.2, 6.4])
    run_main(monkeypatch, tmp_path, flight)
    out = capsys.readouterr().out
    assert "Before failure: 6.000 s" in out
    assert "After failure:  4.000 s" in out
    assert "Total:          10.000 s" in out
    assert (tmp_path / "docs" / "synthetic_flight-roll.png").is_file()


def test_abort_if_field_data_not_always_one(tmp_path, monkeypatch):
    flight = make_flight(tmp_path, [0, 2, 4, 6, 8, 10], [6.0, 6.2, 6.4], engine_values=[1, 0, 1])
    with pytest.raises(SystemExit) as exc:
        run_main(monkeypatch, tmp_path, flight)
    assert "field.data != 1" in str(exc.value)
    assert not (tmp_path / "docs").exists()  # nothing was plotted


def test_abort_if_timestamps_out_of_order(tmp_path, monkeypatch):
    flight = make_flight(tmp_path, [0, 2, 4, 6, 8, 10], [6.4, 6.0, 6.2])
    with pytest.raises(SystemExit) as exc:
        run_main(monkeypatch, tmp_path, flight)
    assert "not increasing" in str(exc.value)
    assert not (tmp_path / "docs").exists()


def test_warning_when_differs_from_expected(tmp_path, monkeypatch, capsys):
    flight = make_flight(tmp_path, [0, 2, 4, 6, 8, 10], [6.0, 6.2, 6.4])
    # Computed 6 s / 4 s. Expected 5 s before (off by 1 s), 4.3 s after (off by 0.3 s).
    run_main(monkeypatch, tmp_path, flight, "--expected-before", "5", "--expected-after", "4.3")
    out = capsys.readouterr().out
    assert "WARNING: before differs" in out
    assert "OK: after within" in out
    assert "WARNING: after" not in out


def test_no_warning_when_within_tolerance(tmp_path, monkeypatch, capsys):
    flight = make_flight(tmp_path, [0, 2, 4, 6, 8, 10], [6.0, 6.2, 6.4])
    run_main(monkeypatch, tmp_path, flight, "--expected-before", "6.3", "--expected-after", "3.8")
    out = capsys.readouterr().out
    assert "WARNING" not in out
