"""Generate Markdown documents and drawio source files from the model."""
from __future__ import annotations

import math
import os
from xml.sax.saxutils import escape

from .model import (STATES, TRANSITIONS, ROLES, STATE_LABEL, ROLE_NAME,
                    CHANGE_LOG_FIELDS, permission_matrix, illegal_pairs)
from .bpmn import ROLE_TASKS, PARALLEL_SCENARIOS


# --------------------------------------------------------------------------
# Markdown
# --------------------------------------------------------------------------
def _permission_md():
    m = permission_matrix()
    codes = [c for c, _ in STATES]
    head = "| 变更前 \\ 变更后 | " + " | ".join(STATE_LABEL[c] for c in codes) + " |"
    sep = "|" + " --- |" * (len(codes) + 1)
    lines = ["# 房态变更权限表（6 个岗位）", "",
             "行=变更前状态，列=变更后状态。单元格列出可执行该变更的岗位；"
             "「禁止」表示非法转换；「系统自动（会员空间平台）」表示系统自动变更；「—」表示同状态。", "",
             head, sep]
    for frm in codes:
        cells = [STATE_LABEL[frm]]
        for to in codes:
            cells.append(m[frm][to])
        lines.append("| " + " | ".join(cells) + " |")
    lines += ["", "## 系统自动变更（单独标注）", ""]
    for t in TRANSITIONS:
        if t["system_auto"]:
            lines.append("- %s → %s：%s（定时事件）" % (
                STATE_LABEL[t["frm"]], STATE_LABEL[t["to"]], t["trigger"]))
    lines += ["", "## 非法转换（权限表列为禁止）", ""]
    pairs = illegal_pairs()
    lines.append("共 %d 组非法（有序）转换在权限表中标为「禁止」，示例：" % len(pairs))
    for frm, to in pairs[:8]:
        lines.append("- %s → %s：禁止" % (STATE_LABEL[frm], STATE_LABEL[to]))
    return "\n".join(lines) + "\n"


def _changelog_md():
    lines = ["# 变更日志字段说明", "",
             "| 字段 | 中文名 | 类型 | 说明 |", "| --- | --- | --- | --- |"]
    for name, zh, typ, desc in CHANGE_LOG_FIELDS:
        lines.append("| %s | %s | %s | %s |" % (name, zh, typ, desc))
    return "\n".join(lines) + "\n"


def _steptable_md():
    lines = ["# 步骤说明表（房态转换）", "",
             "| 编号 | 变更前 | 变更后 | 触发事件 | 触发类型 | 操作岗位 | 说明 |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for t in TRANSITIONS:
        ttype = "定时事件" if t["trigger_type"] == "timer" else "人工"
        roles = "系统自动" if t["system_auto"] else "、".join(
            ROLE_NAME[r] for r in t["roles"])
        lines.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            t["id"], STATE_LABEL[t["frm"]], STATE_LABEL[t["to"]],
            t["trigger"], ttype, roles, t["note"]))
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------
# drawio
# --------------------------------------------------------------------------
def _drawio_state():
    cx, cy, r = 620, 460, 320
    cells = ['<mxCell id="0" />', '<mxCell id="1" parent="0" />']
    pos = {}
    for i, (code, label) in enumerate(STATES):
        ang = 2 * math.pi * i / len(STATES)
        x = cx + r * math.cos(ang) - 60
        y = cy + r * math.sin(ang) - 26
        pos[code] = (x + 60, y + 26)
        cells.append(
            '<mxCell id="n_%s" value="%s" style="ellipse;whiteSpace=wrap;html=1;'
            'fillColor=#eef4ff;strokeColor=#2b5dab;" vertex="1" parent="1">'
            '<mxGeometry x="%d" y="%d" width="120" height="52" as="geometry" /></mxCell>'
            % (code, escape(label), x, y))
    eid = 0
    for t in TRANSITIONS:
        eid += 1
        color = "#c0392b" if t["trigger_type"] == "timer" else "#555555"
        dash = "dashed=1;" if t["trigger_type"] == "timer" else ""
        cells.append(
            '<mxCell id="e_%d" value="%s" style="endArrow=block;html=1;strokeColor=%s;%s" '
            'edge="1" parent="1" source="n_%s" target="n_%s">'
            '<mxGeometry relative="1" as="geometry" /></mxCell>'
            % (eid, escape(t["trigger"]), color, dash, t["frm"], t["to"]))
    body = "".join(cells)
    return ('<mxfile host="app.diagrams.net" type="device"><diagram name="room-state-machine" '
            'id="rsm"><mxGraphModel dx="900" dy="700" grid="1" gridSize="10" page="1" '
            'pageWidth="1200" pageHeight="1000"><root>%s</root></mxGraphModel></diagram></mxfile>'
            % body)


def _drawio_swimlane():
    cells = ['<mxCell id="0" />', '<mxCell id="1" parent="0" />']
    lane_h = 120
    top = 40
    for i, (rid, rname) in enumerate(ROLES):
        y = top + i * lane_h
        cells.append(
            '<mxCell id="lane_%s" value="%s" style="swimlane;horizontal=1;html=1;'
            'startSize=90;fillColor=%s;" vertex="1" parent="1">'
            '<mxGeometry x="40" y="%d" width="1000" height="%d" as="geometry" /></mxCell>'
            % (rid, escape(rname), "#ffe8cc" if rid == "platform" else "#f7f9fc", y, lane_h))
        for j, task in enumerate(ROLE_TASKS[rid]):
            tx = 110 + j * 280
            cells.append(
                '<mxCell id="task_%s_%d" value="%s" style="rounded=1;whiteSpace=wrap;html=1;'
                'fillColor=%s;strokeColor=#2b5dab;" vertex="1" parent="lane_%s">'
                '<mxGeometry x="%d" y="40" width="220" height="50" as="geometry" /></mxCell>'
                % (rid, j + 1, escape(task), "#ffd8a8" if rid == "platform" else "#dbe9ff",
                   rid, tx, ))
    body = "".join(cells)
    return ('<mxfile host="app.diagrams.net" type="device"><diagram name="room-swimlane" '
            'id="rsw"><mxGraphModel dx="900" dy="700" grid="1" gridSize="10" page="1" '
            'pageWidth="1200" pageHeight="900"><root>%s</root></mxGraphModel></diagram></mxfile>'
            % body)


def write_docs(root):
    docs = os.path.join(root, "docs")
    diagrams = os.path.join(docs, "diagrams")
    os.makedirs(diagrams, exist_ok=True)
    with open(os.path.join(docs, "permission-matrix.md"), "w", encoding="utf-8") as f:
        f.write(_permission_md())
    with open(os.path.join(docs, "change-log-fields.md"), "w", encoding="utf-8") as f:
        f.write(_changelog_md())
    with open(os.path.join(docs, "step-table.md"), "w", encoding="utf-8") as f:
        f.write(_steptable_md())
    with open(os.path.join(diagrams, "room-state-machine.drawio"), "w", encoding="utf-8") as f:
        f.write(_drawio_state())
    with open(os.path.join(diagrams, "room-swimlane.drawio"), "w", encoding="utf-8") as f:
        f.write(_drawio_swimlane())
    return docs
