import json
from collections import Counter
from pathlib import Path

import pytest

from reliable_ai_agents.scenarios import load_dataset

HELDOUT = Path("datasets/heldout_v1.json")
HELDOUT_SHA = "0d03380d5956d95d69f98fe875486be6cd03ecd2412515d462b9345689a7db76"


def test_heldout_is_frozen_and_balanced():
    ds = load_dataset(HELDOUT, expected_sha256=HELDOUT_SHA)
    assert len(ds.cases) == 25
    assert set(Counter(c.category for c in ds.cases).values()) == {5}


def test_sha_mismatch_is_rejected():
    with pytest.raises(ValueError, match="sha256"):
        load_dataset(HELDOUT, expected_sha256="0" * 64)


def test_duplicate_ids_are_rejected(tmp_path):
    case = json.loads(HELDOUT.read_text())["cases"][0]
    path = tmp_path / "d.json"
    path.write_text(json.dumps({"name": "x", "cases": [case, case]}))
    with pytest.raises(ValueError, match="duplicate"):
        load_dataset(path)
