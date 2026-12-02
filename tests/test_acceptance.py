"""Acceptance-criteria tests for order 2710 (S1-BP-010).

Each test maps to an acceptance criterion. A dedicated reverse-control test
proves the checks actually fail when an artifact is tampered with.
"""
import pytest
from lxml import etree

from roomstatemachine import (
    STATES, ROLES, TRANSITIONS, CHANGE_LOG_FIELDS, EXPECTED,
    permission_matrix, illegal_pairs, system_auto_transitions,
)
from roomstatemachine.validator import validate
from roomstatemachine.checks import main as checks_main
from roomstatemachine.simulator import (
    RoomStateMachine, IllegalTransition, reservation_expiry_due, expiry_mark_due,
)

BPMN = "{http://www.omg.org/spec/BPMN/20100524/MODEL}"


# --- AC1 -------------------------------------------------------------
def test_ac1_eight_states(bpmn_path):
    assert len(STATES) == 8
    v = validate(bpmn_path)
    assert v["state_count"] == 8
    assert v["state_labels_ok"] is True


def test_ac1_every_transition_has_trigger(bpmn_path):
    for t in TRANSITIONS:
        assert t["trigger"] and t["trigger"].strip()
    v = validate(bpmn_path)
    assert v["transition_count"] >= len(TRANSITIONS)
    assert v["trigger_coverage"] == 1.0
    assert v["transitions_without_trigger"] == []


def test_ac1_illegal_transitions_forbidden_in_matrix():
    m = permission_matrix()
    illegal = illegal_pairs()
    assert len(illegal) > 0
    for frm, to in illegal:
        assert m[frm][to] == "禁止"
    for frm, row in m.items():
        for to, cell in row.items():
            if frm == to:
                assert cell == "—"
            else:
                assert cell == "禁止" or cell.strip()


# --- AC2 -------------------------------------------------------------
def test_ac2_two_timer_events(bpmn_path):
    v = validate(bpmn_path)
    assert v["timer_count"] == EXPECTED["timer_count"] == 2
    assert v["timer_has_90day_mark"] is True
    assert v["timer_has_release"] is True
    timer_triggers = [t for t in TRANSITIONS if t["trigger_type"] == "timer"]
    assert len(timer_triggers) == 2
    names = " ".join(t["trigger"] for t in timer_triggers)
    assert "90" in names and ("释放" in names or "到期" in names)


def test_ac2_timer_due_helpers():
    from datetime import datetime, timedelta
    base = datetime(2026, 1, 1, 0, 0, 0)
    assert reservation_expiry_due(base, now=base + timedelta(days=6)) is False
    assert reservation_expiry_due(base, now=base + timedelta(days=7)) is True
    end = datetime(2026, 12, 31)
    assert expiry_mark_due(end, now=datetime(2026, 10, 1)) is False
    assert expiry_mark_due(end, now=datetime(2026, 10, 2)) is True


# --- AC3 -------------------------------------------------------------
def test_ac3_parallel_gateways(bpmn_path):
    v = validate(bpmn_path)
    assert v["parallel_gateways"] == EXPECTED["parallel_gateways"] == 6
    assert v["parallel_scenarios"] == EXPECTED["parallel_scenarios"] == 3
    assert v["scenario_rooms_ok"] is True
    tree = etree.parse(bpmn_path)
    gids = [g.get("id") for g in tree.getroot().iter(BPMN + "parallelGateway")]
    for code in ("EXPAND", "SHRINK", "SWAP"):
        assert "Gateway_SCN_%s_split" % code in gids
        assert "Gateway_SCN_%s_join" % code in gids


# --- AC4 -------------------------------------------------------------
def test_ac4_six_roles_and_system_auto(bpmn_path):
    assert len(ROLES) == 6
    v = validate(bpmn_path)
    assert v["role_count"] == 6
    assert v["role_names_ok"] is True
    assert v["system_auto_marked"] is True
    auto = system_auto_transitions()
    assert len(auto) == 2
    for t in auto:
        assert t["system_auto"] is True
        assert "platform" in t["roles"]


def test_ac4_matrix_covers_six_roles():
    m = permission_matrix()
    roles = set()
    for row in m.values():
        for cell in row.values():
            if cell in ("—", "禁止"):
                continue
            names = cell.replace("系统自动（", "").rstrip("）").split("、")
            roles.update(n for n in names if n)
    assert len(roles) == 6


def test_change_log_fields_seven():
    assert len(CHANGE_LOG_FIELDS) == 7
    names = [f[0] for f in CHANGE_LOG_FIELDS]
    for required in ("room_no", "from_state", "to_state", "reason",
                     "related_ref", "role", "changed_at"):
        assert required in names


# --- validator / CLI -------------------------------------------------
def test_checks_cli_returns_zero(bpmn_path):
    assert checks_main([bpmn_path]) == 0


# --- simulator -------------------------------------------------------
def test_simulator_legal_path_and_illegal_rejected():
    m = RoomStateMachine("R-TEST-01")
    m.fire("RESERVED", "investment", reason="预留")
    m.fire("SIGNED_PENDING_MOVEIN", "member_manager", reason="签约")
    m.fire("LEASED", "front_desk", reason="入驻")
    assert m.state == "LEASED"
    with pytest.raises(IllegalTransition):
        m.fire("VACANT", "investment", reason="非法直跳")
    with pytest.raises(IllegalTransition):
        m.fire("EXPIRING", "front_desk", reason="角色不符")
    m.fire("EXPIRING", "system", reason="到期前90天")
    assert m.state == "EXPIRING"


def test_simulator_maintenance_restores_previous():
    m = RoomStateMachine("R-TEST-02")
    m.fire("RESERVED", "investment")
    m.fire("MAINTENANCE", "operations", reason="报修")
    assert m.state == "MAINTENANCE"
    m.fire("RESERVED", "operations", reason="维修完成")
    assert m.state == "RESERVED"


# --- reverse control: tampering must fail the checks -----------------
def _tamper_remove_state(src, dst):
    tree = etree.parse(src)
    root = tree.getroot()
    victim = root.find(".//" + BPMN + "task[@id='State_MAINTENANCE']")
    assert victim is not None
    victim.getparent().remove(victim)
    tree.write(dst, encoding="UTF-8", xml_declaration=True)


def test_reverse_control_remove_state_fails(bpmn_path, tmp_path):
    tampered = tmp_path / "tampered.bpmn"
    _tamper_remove_state(bpmn_path, str(tampered))
    v = validate(str(tampered))
    assert v["state_count"] == 7
    assert checks_main([str(tampered)]) == 1


def test_reverse_control_blank_trigger_fails(bpmn_path, tmp_path):
    tree = etree.parse(bpmn_path)
    root = tree.getroot()
    flow = root.find(".//" + BPMN + "sequenceFlow[@id='Flow_T1']")
    assert flow is not None
    flow.set("name", "")
    tampered = tmp_path / "blank_trigger.bpmn"
    tree.write(str(tampered), encoding="UTF-8", xml_declaration=True)
    v = validate(str(tampered))
    assert v["trigger_coverage"] < 1.0
    assert checks_main([str(tampered)]) == 1
