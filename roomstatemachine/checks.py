"""CLI: validate the BPMN XML and print a machine-readable report.

Usage:
    python -m roomstatemachine.checks <bpmn.xml> [--json]
"""
from __future__ import annotations

import json
import sys

from .model import EXPECTED
from .validator import validate


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    as_json = "--json" in argv
    argv = [a for a in argv if a != "--json"]
    if not argv:
        print("usage: python -m roomstatemachine.checks <bpmn.xml> [--json]")
        return 2
    path = argv[0]
    res = validate(path)
    if as_json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    print("== room-state BPMN validation ==")
    print("state_count        :", res["state_count"], "(expected %d)" % EXPECTED["state_count"])
    print("state_labels_ok    :", res["state_labels_ok"])
    print("transition_count   :", res["transition_count"])
    print("trigger_coverage   :", res["trigger_coverage"])
    print("timer_count        :", res["timer_count"], "(expected %d)" % EXPECTED["timer_count"])
    print("timer_has_90day    :", res["timer_has_90day_mark"])
    print("parallel_gateways  :", res["parallel_gateways"], "(expected %d)" % EXPECTED["parallel_gateways"])
    print("parallel_scenarios :", res["parallel_scenarios"], "(expected %d)" % EXPECTED["parallel_scenarios"])
    print("role_count         :", res["role_count"], "(expected %d)" % EXPECTED["role_count"])
    print("role_names_ok      :", res["role_names_ok"])
    print("system_auto_tasks  :", res["system_auto_tasks"])
    ok = (
        res["state_count"] == EXPECTED["state_count"]
        and res["state_labels_ok"]
        and res["trigger_coverage"] == 1.0
        and res["timer_count"] == EXPECTED["timer_count"]
        and res["timer_has_90day_mark"] and res["timer_has_release"]
        and res["parallel_gateways"] == EXPECTED["parallel_gateways"]
        and res["parallel_scenarios"] == EXPECTED["parallel_scenarios"]
        and res["role_count"] == EXPECTED["role_count"]
        and res["role_names_ok"] and res["system_auto_marked"]
    )
    print("RESULT             :", "OK" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
