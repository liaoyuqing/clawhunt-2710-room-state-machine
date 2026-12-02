"""Generate a BPMN 2.0 XML blueprint from the room-state model.

Output: one <definitions> document with three processes:
  * Process_RoomStateMachine - 8 room-state tasks + trigger-annotated flows
    + the two timer events (AC1, AC2)
  * Process_RoomChangeSwimlane - a 6-lane swimlane with system-auto marker (AC4)
  * Process_RoomChangeParallel - 3 parallel-gateway scenarios (AC3)
"""
from __future__ import annotations

from lxml import etree

from .model import STATES, ROLES, TRANSITIONS

BPMN_NS = "http://www.omg.org/spec/BPMN/20100524/MODEL"
BPMN = "{%s}" % BPMN_NS

# Role -> demo tasks for the swimlane process (AC4).
ROLE_TASKS = {
    "investment": ["提交预留申请", "提交扩租/换房意向"],
    "member_manager": ["签约确认", "受理退租申请", "续约确认"],
    "front_desk": ["入驻核验", "退租验房"],
    "operations": ["报修登记", "维修完成恢复"],
    "finance": ["收款确认", "押金结算"],
    "platform": ["定时扫描预留到期", "定时扫描到期前90天", "系统自动变更落库"],
}

PARALLEL_SCENARIOS = [
    ("扩租", "SCN_EXPAND", ("原房间", "新增房间")),
    ("缩租", "SCN_SHRINK", ("原房间", "退还房间")),
    ("换房", "SCN_SWAP", ("原房间", "目标房间")),
]


def _sub(parent, tag, **attrs):
    el = etree.SubElement(parent, BPMN + tag)
    for k, v in attrs.items():
        el.set(k, str(v))
    return el


def _doc(parent, text):
    d = etree.SubElement(parent, BPMN + "documentation")
    d.text = text
    return d


def build_tree():
    defs = etree.Element(BPMN + "definitions", nsmap={
        "bpmn": BPMN_NS,
        "xsi": "http://www.w3.org/2001/XMLSchema-instance",
    })
    defs.set("id", "Definitions_RoomStateMachine")
    defs.set("targetNamespace", "urn:clawhunt:2710:room-state")
    defs.set("exporter", "roomstatemachine 1.0")

    _state_machine_process(defs)
    _swimlane_process(defs)
    _parallel_process(defs)
    return defs


def _state_machine_process(defs):
    p = _sub(defs, "process", id="Process_RoomStateMachine",
             name="房态状态机", isExecutable="false")
    _doc(p, "8 个房态的完整状态机；每条转换的 sequenceFlow 以 name 标注触发事件。")
    _sub(p, "startEvent", id="StartEvent_RoomState", name="房态变更受理")

    # 8 room-state tasks (AC1)
    for code, label in STATES:
        t = _sub(p, "task", id="State_" + code, name=label)
        _doc(t, "STATE:" + code)

    # transitions (AC1 trigger annotations) + timer events (AC2)
    for tr in TRANSITIONS:
        src = "State_" + tr["frm"]
        dst = "State_" + tr["to"]
        if tr["trigger_type"] == "timer":
            ev = _sub(p, "intermediateCatchEvent", id="Timer_" + tr["id"],
                      name="定时事件：" + tr["trigger"])
            td = _sub(ev, "timerEventDefinition", id="TimerDef_" + tr["id"])
            if "90" in tr["trigger"]:
                _sub(td, "timeDuration").text = "PT0S"
                _doc(ev, "TIMER:PT90D OFFSET")
            else:
                _sub(td, "timeDuration").text = "PT168H"
                _doc(ev, "TIMER:PT7D")
            f1 = _sub(p, "sequenceFlow", id="Flow_" + tr["id"] + "_in",
                      name=tr["trigger"], sourceRef=src, targetRef=ev.get("id"))
            _doc(f1, "TRANSITION:" + tr["id"])
            f2 = _sub(p, "sequenceFlow", id="Flow_" + tr["id"] + "_out",
                      name=tr["trigger"], sourceRef=ev.get("id"), targetRef=dst)
            _doc(f2, "TRANSITION:" + tr["id"])
        else:
            f = _sub(p, "sequenceFlow", id="Flow_" + tr["id"], name=tr["trigger"],
                     sourceRef=src, targetRef=dst)
            _doc(f, "TRANSITION:" + tr["id"])
    _sub(p, "endEvent", id="EndEvent_RoomState", name="房态变更结束")


def _swimlane_process(defs):
    p = _sub(defs, "process", id="Process_RoomChangeSwimlane",
             name="房态变更申请与确认泳道图", isExecutable="false")
    _doc(p, "泳道到岗位：招商、会员经理、前台、运营、财务、会员空间平台；系统自动变更单独标注。")
    lane_set = _sub(p, "laneSet", id="LaneSet_RoomChange")
    for rid, rname in ROLES:
        lane = _sub(lane_set, "lane", id="Lane_" + rid, name=rname)
        for i, task_name in enumerate(ROLE_TASKS[rid], start=1):
            tid = "Task_%s_%d" % (rid, i)
            extra = {"id": tid, "name": task_name}
            if rid == "platform":
                extra["data-system-auto"] = "true"
            t = _sub(p, "task", **extra)
            _sub(lane, "flowNodeRef").text = tid
    _sub(p, "startEvent", id="StartEvent_Swimlane", name="变更申请")
    _sub(p, "endEvent", id="EndEvent_Swimlane", name="变更确认")


def _parallel_process(defs):
    p = _sub(defs, "process", id="Process_RoomChangeParallel",
             name="扩租/缩租/换房并行网关", isExecutable="false")
    _doc(p, "扩租、缩租、换房都用并行网关表示两个房间同时变更。")
    _sub(p, "startEvent", id="StartEvent_Parallel", name="多房间变更发起")
    prev = "StartEvent_Parallel"
    for zh, code, rooms in PARALLEL_SCENARIOS:
        sp = _sub(p, "subProcess", id="SubProcess_" + code, name=zh + "场景")
        split = _sub(sp, "parallelGateway", id="Gateway_" + code + "_split",
                     name=zh + "并行拆分")
        join = _sub(sp, "parallelGateway", id="Gateway_" + code + "_join",
                    name=zh + "并行汇合")
        _doc(split, "PARALLEL_SPLIT:" + code)
        _doc(join, "PARALLEL_JOIN:" + code)
        room_ids = []
        for idx, room in enumerate(rooms, start=1):
            rid = "Task_%s_room%d" % (code, idx)
            _sub(sp, "task", id=rid, name=room + "变更")
            room_ids.append(rid)
        _sub(sp, "sequenceFlow", id="Flow_%s_split_1" % code,
             sourceRef=split.get("id"), targetRef=room_ids[0])
        _sub(sp, "sequenceFlow", id="Flow_%s_split_2" % code,
             sourceRef=split.get("id"), targetRef=room_ids[1])
        _sub(sp, "sequenceFlow", id="Flow_%s_join_1" % code,
             sourceRef=room_ids[0], targetRef=join.get("id"))
        _sub(sp, "sequenceFlow", id="Flow_%s_join_2" % code,
             sourceRef=room_ids[1], targetRef=join.get("id"))
        _sub(p, "sequenceFlow", id="Flow_%s_prev" % code,
             sourceRef=prev, targetRef=sp.get("id"))
        prev = sp.get("id")
    _sub(p, "endEvent", id="EndEvent_Parallel", name="多房间变更完成")


def write_bpmn(path):
    tree = etree.ElementTree(build_tree())
    tree.write(path, encoding="UTF-8", xml_declaration=True, pretty_print=True)
    return path
