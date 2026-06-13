"""Tests for the append-only run log (common.runlog)."""

from common.runlog import RunRecord, log_run, read_runs


def test_log_and_read_roundtrip(tmp_path):
    log = tmp_path / "run_log.jsonl"
    rid1 = log_run(
        RunRecord(kind="centrality", town="Testville", metrics={"top": 0.5}),
        log_path=log,
    )
    rid2 = log_run(
        RunRecord(kind="calibration", town="Testville", metrics={"geh": 4.2}),
        log_path=log,
    )
    runs = read_runs(log)
    assert len(runs) == 2
    assert runs[0]["run_id"] == rid1
    assert runs[1]["run_id"] == rid2
    assert runs[1]["kind"] == "calibration"
    assert runs[0]["town"] == "Testville"
    # Each record carries a timestamp and provenance.
    assert "timestamp" in runs[0]


def test_read_missing_log_returns_empty(tmp_path):
    assert read_runs(tmp_path / "nope.jsonl") == []
