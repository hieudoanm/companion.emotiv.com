"""Experiment protocol and benchmark validation tests."""

from emotive_eeg_desktop.core.benchmarks import run_benchmarks
from emotive_eeg_desktop.core.experiment import PROTOCOL, TOTAL_DURATION, phase_at


def test_protocol_phase_order_and_duration():
    assert TOTAL_DURATION == sum(phase.duration for phase in PROTOCOL) == 300.0
    assert [phase.key for phase in PROTOCOL] == [
        "baseline",
        "feedback_1",
        "rest",
        "feedback_2",
        "transfer",
    ]
    assert phase_at(0)[1].key == "baseline"
    assert phase_at(120.1)[1].key == "feedback_1"
    assert phase_at(211)[1].key == "feedback_2"
    assert phase_at(299.9)[1].key == "transfer"


def test_validation_benchmarks_pass():
    report = run_benchmarks()
    assert report["all_passed"], [r for r in report["results"] if not r["passed"]]
    assert report["passed"] == report["total"]
