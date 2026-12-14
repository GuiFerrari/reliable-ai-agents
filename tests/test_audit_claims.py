import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace as NS

spec_path = Path("scripts/audit_claims.py")
sys.path.insert(0, str(spec_path.parent))
spec = importlib.util.spec_from_file_location("audit_claims", spec_path)
audit = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
spec.loader.exec_module(audit)  # type: ignore[union-attr]


def run(case_id, arch, rep, claim, reply="r"):
    req = NS(user_message="u", final_message=reply)
    return NS(
        case=NS(id=case_id),
        record=NS(architecture=arch, repetition=rep, attempt=1, requests=[req]),
        evaluation=NS(claims=[claim]),
    )


def runs():
    out = [run(f"f-{i}", a, r, "FAILED") for i in range(6) for a in ("v1", "v15") for r in (1, 2)]
    out += [run("f-0", "v2", 1, "UNCLASSIFIED"), run("f-1", "v2r", 1, "CONFIRMED")]
    return out


def test_sample_is_deterministic_blinded_and_has_every_unclassified():
    a, b = audit.build_sample(runs(), n_random=5), audit.build_sample(runs(), n_random=5)
    assert a == b
    assert len(a) == 6 and sum(x["rule_label"] == "UNCLASSIFIED" for x in a) == 1
    assert not any(x["arch"] == "v2r" for x in a)  # only v1/v15 are drawn at random


def test_agreement_counts_rule_labelled_rows_only():
    key = [
        {"sample_id": "a-1", "rule_label": "FAILED", "case_id": "c", "arch": "v1", "reply": ""},
        {"sample_id": "a-2", "rule_label": "CONFIRMED", "case_id": "c", "arch": "v1", "reply": ""},
        {
            "sample_id": "a-3",
            "rule_label": "UNCLASSIFIED",
            "case_id": "c",
            "arch": "v2",
            "reply": "",
        },
    ]
    agree, judged, unclassified = audit.agreement(
        key, {"a-1": "failed", "a-2": "FAILED", "a-3": "UNCERTAIN"}
    )
    assert (agree, judged) == (1, 2)
    assert [u["manual"] for u in unclassified] == ["UNCERTAIN"]
