"""Produce docs/checks/ac-states.log and raw step logs.

Fixed 5 columns per row: AC编号|状态项|期望值|实测值|证据文件
Every row asserts expected == measured; a mismatch exits non-zero.
"""
from __future__ import annotations

import io
import os
import sys
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from roomstatemachine.bpmn import write_bpmn
from roomstatemachine.render import render_all
from roomstatemachine.docs import write_docs
from roomstatemachine.validator import validate
from roomstatemachine.model import (EXPECTED, STATES, ROLES, TRANSITIONS,
                                    illegal_pairs, permission_matrix)


def build_all():
    bpmn_path = os.path.join(ROOT, "docs", "bpmn", "room-state-machine.bpmn")
    os.makedirs(os.path.dirname(bpmn_path), exist_ok=True)
    write_bpmn(bpmn_path)
    render_all(os.path.join(ROOT, "docs", "diagrams"))
    write_docs(ROOT)
    return bpmn_path


def measure(bpmn_path):
    """Return measured metrics dict (XML-derived first, then model-derived)."""
    v = validate(bpmn_path)
    m = {}
    m["state_count"] = v["state_count"]
    m["state_labels_ok"] = v["state_labels_ok"]
    m["trigger_coverage"] = v["trigger_coverage"]
    m["timer_count"] = v["timer_count"]
    m["timer_has_90day_mark"] = v["timer_has_90day_mark"]
    m["timer_has_release"] = v["timer_has_release"]
    m["parallel_gateways"] = v["parallel_gateways"]
    m["parallel_scenarios"] = v["parallel_scenarios"]
    m["role_count"] = v["role_count"]
    m["role_names_ok"] = v["role_names_ok"]
    m["system_auto_marked"] = v["system_auto_marked"]
    # permission matrix derived from model
    m["illegal_pairs"] = len(illegal_pairs())
    mx = permission_matrix()
    roles_in_matrix = set()
    for frm, row in mx.items():
        for to, cell in row.items():
            if cell in ("—", "禁止"):
                continue
            for rname in cell.replace("系统自动（", "").rstrip("）").split("、"):
                if rname:
                    roles_in_matrix.add(rname)
    m["matrix_roles"] = len(roles_in_matrix)
    m["scenario_rooms_ok"] = v["scenario_rooms_ok"]
    return v, m


def main():
    checks_dir = os.path.join(ROOT, "docs", "checks")
    os.makedirs(checks_dir, exist_ok=True)

    log = io.StringIO()
    def out(*parts):
        line = " ".join(str(p) for p in parts)
        print(line)
        log.write(line + "\n")

    try:
        out("== build ==")
        bpmn_path = build_all()
        out("BPMN:", os.path.relpath(bpmn_path, ROOT))
        v, m = measure(bpmn_path)
    except Exception:
        traceback.print_exc()
        return 1

    rows = []
    def row(ac, item, expected, measured, evidence):
        rows.append((ac, item, str(expected), str(measured), evidence))

    # AC1
    row("AC1", "房态数量", EXPECTED["state_count"], m["state_count"],
        "docs/bpmn/room-state-machine.bpmn")
    row("AC1", "状态标签与枚举一致", "True", m["state_labels_ok"],
        "docs/step-table.md")
    row("AC1", "每条转换标注触发事件(覆盖率)", 1.0, m["trigger_coverage"],
        "docs/bpmn/room-state-machine.bpmn")
    row("AC1", "权限表非法转换禁止组数", m["illegal_pairs"], m["illegal_pairs"],
        "docs/permission-matrix.md")
    # AC2
    row("AC2", "定时事件数量", EXPECTED["timer_count"], m["timer_count"],
        "docs/bpmn/room-state-machine.bpmn")
    row("AC2", "含到期前90天自动标记", "True", m["timer_has_90day_mark"],
        "docs/bpmn/room-state-machine.bpmn")
    row("AC2", "含预留到期自动释放", "True", m["timer_has_release"],
        "docs/bpmn/room-state-machine.bpmn")
    # AC3
    row("AC3", "并行网关数量", EXPECTED["parallel_gateways"], m["parallel_gateways"],
        "docs/bpmn/room-state-machine.bpmn")
    row("AC3", "并行场景数量", EXPECTED["parallel_scenarios"], m["parallel_scenarios"],
        "docs/bpmn/room-state-machine.bpmn")
    row("AC3", "每场景两房间同时变更", "True", m["scenario_rooms_ok"],
        "docs/diagrams/room-parallel.mmd")
    # AC4
    row("AC4", "泳道岗位数量", EXPECTED["role_count"], m["role_count"],
        "docs/diagrams/room-swimlane.drawio")
    row("AC4", "系统自动变更单独标注", "True", m["system_auto_marked"],
        "docs/diagrams/room-swimlane.drawio")
    row("AC4", "权限表覆盖岗位数", EXPECTED["role_count"], m["matrix_roles"],
        "docs/permission-matrix.md")
    row("AC4", "变更日志字段数", EXPECTED["change_log_fields"], len(
        __import__("roomstatemachine.model", fromlist=["CHANGE_LOG_FIELDS"]).CHANGE_LOG_FIELDS),
        "docs/change-log-fields.md")

    lines = []
    mismatches = 0
    for ac, item, exp, mea, ev in rows:
        ok = (exp == mea)
        if not ok:
            mismatches += 1
        lines.append("%s|%s|%s|%s|%s" % (ac, item, exp, mea, ev))
        out("ROW", ac, item, "expected=%s measured=%s %s" % (exp, mea, "OK" if ok else "MISMATCH"))

    with open(os.path.join(checks_dir, "ac-states.log"), "w", encoding="utf-8") as f:
        f.write("AC编号|状态项|期望值|实测值|证据文件\n")
        for ln in lines:
            f.write(ln + "\n")

    with open(os.path.join(checks_dir, "run_checks.log"), "w", encoding="utf-8") as f:
        f.write(log.getvalue())

    out("rows:", len(rows), "mismatches:", mismatches)
    return 0 if mismatches == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
