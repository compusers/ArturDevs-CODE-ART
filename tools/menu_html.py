"""Build a self-contained, local-only configuration menu from a pending plan."""
import argparse
import json
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1] / "config" / "menu.html"


def build_menu(plan):
    if plan.get("status") != "configuration-required" or not plan.get("menu"):
        raise ValueError("only unresolved projects need a menu")
    # JSON is data, not HTML; escaping '<' prevents closing the script element.
    payload = json.dumps(plan, ensure_ascii=True, allow_nan=False).replace("<", "\\u003c").replace("&", "\\u0026")
    return TEMPLATE.read_text(encoding="utf-8").replace("__CODE_ART_PLAN__", payload, 1)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    if args.plan.stat().st_size > 1024 * 1024:
        p.error("plan too large")
    args.output.write_text(build_menu(json.loads(args.plan.read_text(encoding="utf-8"))), encoding="utf-8")
