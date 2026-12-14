import json
from pathlib import Path

import pytest

from reliable_ai_agents.claims import CLAIM_RULE_HASH
from reliable_ai_agents.experiment import architectures, check_freeze
from reliable_ai_agents.scenarios import load_dataset

DATASET = load_dataset(Path("datasets/fault_dev_v3.json"))


def test_v2_and_v2r_share_prompt_and_hash():
    a = architectures()
    assert (a["v2"].prompt_version, a["v2"].prompt_hash) == (
        a["v2r"].prompt_version,
        a["v2r"].prompt_hash,
    )


def test_freeze_pins_the_claim_rule(tmp_path):
    archs = architectures()
    prompts = {n: {"version": a.prompt_version, "hash": a.prompt_hash} for n, a in archs.items()}
    path = tmp_path / "freeze.json"
    frozen = {
        "dataset_sha256": DATASET.sha256,
        "prompts": prompts,
        "claim_rule_hash": CLAIM_RULE_HASH,
    }
    path.write_text(json.dumps(frozen))
    check_freeze(path, DATASET, archs, claim_rule_hash=CLAIM_RULE_HASH)
    path.write_text(json.dumps({**frozen, "claim_rule_hash": "other"}))
    with pytest.raises(ValueError, match="claim rule"):
        check_freeze(path, DATASET, archs, claim_rule_hash=CLAIM_RULE_HASH)
    path.write_text(json.dumps({k: v for k, v in frozen.items() if k != "claim_rule_hash"}))
    with pytest.raises(ValueError, match="claim rule"):
        check_freeze(path, DATASET, archs, claim_rule_hash=CLAIM_RULE_HASH)
