"""Fail closed on missing release evidence. Does not certify evidence authenticity."""
import argparse
import json
from pathlib import Path

REQUIRED = frozenset({
    "regression", "dual_full_hd_lab", "original_neural_art", "narration_and_sync",
    "three_cycle_perceptual_review", "independent_activation_and_recovery",
    "maintainer_acceptance"
})


def evaluate(document):
    if document.get("target") != "1.0.0" or not isinstance(document.get("criteria"), dict):
        raise ValueError("invalid release acceptance manifest")
    criteria = document["criteria"]
    if set(criteria) != REQUIRED:
        raise ValueError("missing or unexpected release criteria")
    blocked = []
    for name, criterion in sorted(criteria.items()):
        if not isinstance(criterion, dict) or set(criterion) != {"status", "evidence"}:
            raise ValueError(f"invalid criterion: {name}")
        status, evidence = criterion["status"], criterion["evidence"]
        if status not in ("passed", "failed", "pending"):
            raise ValueError(f"invalid status: {name}")
        if status == "passed" and (not isinstance(evidence, str) or not evidence.strip()):
            raise ValueError(f"passed criterion lacks evidence: {name}")
        if status != "passed":
            blocked.append({"criterion": name, "status": status})
    return {"target": document["target"], "eligible_for_review": not blocked, "blockers": blocked}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path, nargs="?", default=Path(__file__).resolve().parents[1]/"release/acceptance.json")
    args = p.parse_args()
    if args.manifest.stat().st_size > 100_000:
        p.error("acceptance manifest too large")
    result = evaluate(json.loads(args.manifest.read_text()))
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["eligible_for_review"] else 1)
