"""Validate a generated BPMN 2.0 XML against the acceptance criteria.

Returns a plain dict of measured values that the checks CLI and pytest
assert against. Every metric is computed by parsing the XML (not the model),
so a malformed or tampered XML is caught.
"""
from __future__ import annotations

from lxml import etree

from .model import STATE_LABEL, ROLE_NAME

BPMN_NS = "http://www.omg.org/spec/BPMN/20100524/MODEL"
BPMN = "{%s}" % BPMN_NS


def _all(root, tag):
    return root.findall(".//" + BPMN + tag)


def validate(path):
    tree = etree.parse(path)
    root = tree.getroot()

    result = {}

    # --- AC1: 8 states, each transition labelled with a trigger event -----
    state_tasks = [t for t in _all(root, "task")
                   if (t.get("id") or "").startswith("State_")]
    state_codes = [t.get("id")[len("State_"):] for t in state_tasks]
    state_labels = [t.get("name") for t in state_tasks]
    result["state_count"] = len(state_tasks)
    result["state_labels"] = state_labels
    result["state_labels_ok"] = all(
        STATE_LABEL.get(code) == label
        for code, label in zip(state_codes, state_labels)
    )

    transition_flows = []
    for f in _all(root, "sequenceFlow"):
        docs = [d.text or "" for d in f.findall(BPMN + "documentation")]
        if any(d.startswith("TRANSITION:") for d in docs):
            transition_flows.append(f)
    result["transition_count"] = len(transition_flows)
    result["transitions_without_trigger"] = [
        f.get("id") for f in transition_flows if not (f.get("name") or "").strip()
    ]
    result["trigger_coverage"] = (
        round(1 - len(result["transitions_without_trigger"]) / len(transition_flows), 3)
        if transition_flows else 0.0
    )

    # illegal transitions must exist in the permission matrix (checked in CLI/tests);
    # here we expose the legal pair set implied by the XML.
    pairs = set()
    for f in transition_flows:
        pairs.add((f.get("sourceRef"), f.get("targetRef")))
    result["flow_pairs"] = sorted([list(p) for p in pairs])

    # --- AC2: two timer events (auto-release + 90-day pre-expiry) ---------
    timers = _all(root, "intermediateCatchEvent")
    result["timer_count"] = len([
        t for t in timers if t.find(BPMN + "timerEventDefinition") is not None
    ])
    timer_names = [t.get("name") or "" for t in timers]
    result["timer_has_90day_mark"] = any("90" in n for n in timer_names)
    result["timer_has_release"] = any("到期" in n or "释放" in n for n in timer_names)

    # --- AC3: parallel gateways for two-room simultaneous change ----------
    gateways = [g for g in _all(root, "parallelGateway")
                if (g.get("id") or "").startswith("Gateway_")]
    result["parallel_gateways"] = len(gateways)
    scenario_codes = set()
    for g in gateways:
        parts = (g.get("id") or "").split("_")
        if len(parts) >= 4 and parts[0] == "Gateway":
            scenario_codes.add("_".join(parts[1:-1]))
    result["parallel_scenarios"] = len(scenario_codes)
    result["has_gateway_name_parallel"] = all("并行" in (g.get("name") or "")
                                              for g in gateways)
    # every parallel scenario sub-process must contain exactly two room tasks
    scenario_rooms_ok = True
    for sp in _all(root, "subProcess"):
        rids = [t.get("id") for t in sp.findall(BPMN + "task")]
        if any((r or "").startswith("Task_") for r in rids):
            if len(rids) != 2:
                scenario_rooms_ok = False
    result["scenario_rooms_ok"] = scenario_rooms_ok

    # --- AC4: 6 lanes + system-auto marker --------------------------------
    lanes = _all(root, "lane")
    lane_names = [l.get("name") for l in lanes]
    result["role_count"] = len(lanes)
    result["role_names"] = lane_names
    result["role_names_ok"] = sorted(lane_names) == sorted(ROLE_NAME.values())
    auto_tasks = [t for t in _all(root, "task")
                  if (t.get("data-system-auto") or "") == "true"]
    result["system_auto_tasks"] = len(auto_tasks)
    result["system_auto_marked"] = len(auto_tasks) > 0

    return result
