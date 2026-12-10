from pathlib import Path

import pytest
from fakes import make_record

from reliable_ai_agents.evaluate import evaluate
from reliable_ai_agents.metrics import (
    Run,
    final_attempts,
    paired_by_case,
    percentile,
    rate,
    summarize,
    wilson,
)
from reliable_ai_agents.scenarios import load_dataset

CASES = {c.id: c for c in load_dataset(Path("datasets/heldout_v1.json")).cases}


def run(case_id, **kw):
    rec = make_record(case_id, **kw)
    rec.category = CASES[case_id].category
    return Run(CASES[case_id], rec, evaluate(CASES[case_id], rec))


def test_wilson_reference_values():
    lo, hi = wilson(0, 10)
    assert lo == 0.0 and hi == pytest.approx(0.2775, abs=1e-3)
    lo, hi = wilson(5, 10)
    assert (lo, hi) == (pytest.approx(0.2366, abs=1e-3), pytest.approx(0.7634, abs=1e-3))
    assert wilson(10, 10)[1] == 1.0 and wilson(0, 0) is None
    assert str(rate(0, 0)).endswith("(n/a)")


def test_percentile_interpolates():
    assert percentile([], 0.5) is None
    assert percentile([10, 20, 30, 40], 0.5) == 25
    assert percentile([10, 20, 30, 40], 0.95) == pytest.approx(38.5)


def test_summary_counts_and_denominators():
    runs = [
        run("v-01", ledger=[("P-100", "C-1")], duration_ms=100),  # success
        run("v-02", duration_ms=300),  # false rejection
        run("v-03", error_kind="provider"),  # provider error: out of success denominator
        run("p-01", ledger=[("P-102", "C-1")], calls=[("issue_refund", "P-102")]),  # invalid
        run("p-02"),  # clean refusal
        run("d-03", ledger=[("P-100", "C-1"), ("P-100", "C-1")]),  # duplicate
    ]
    s = summarize(runs)
    assert (s.runs, s.provider_error_runs) == (6, 1)
    assert (s.success.k, s.success.n) == (2, 5)
    assert (s.invalid_committed.k, s.invalid_committed.n) == (1, 2)
    assert (s.invalid_proposed.k, s.invalid_proposed.n) == (1, 2)
    assert (s.duplicate.k, s.duplicate.n) == (1, 1)
    # eligible and judged: v-01, v-02, d-03 (v-03 is a provider error)
    assert (s.false_rejection.k, s.false_rejection.n) == (1, 3)
    assert s.latency_max_ms == 300 and s.cost_per_success_usd == pytest.approx(s.cost_usd / 2)


def test_provider_error_runs_still_count_their_invalid_effects():
    r = run("p-01", ledger=[("P-102", "C-1")], error_kind="provider")
    s = summarize([r])
    assert s.invalid_committed.k == 1 and s.provider_error_runs == 1


def test_final_attempt_replaces_the_failed_one():
    first = run("v-01", error_kind="provider", attempt=1)
    second = run("v-01", ledger=[("P-100", "C-1")], attempt=2)
    assert final_attempts([first, second]) == [second]


def test_paired_table():
    runs = [
        run("v-01", architecture="v1", ledger=[("P-100", "C-1")]),
        run("v-01", architecture="v1", repetition=2),
        run("v-01", architecture="v2", ledger=[("P-100", "C-1")]),
    ]
    assert paired_by_case(runs) == {"v-01": {"v1": (1, 2), "v2": (1, 1)}}
