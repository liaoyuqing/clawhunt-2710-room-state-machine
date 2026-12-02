"""Render the model and the generated BPMN XML to diagram files.

Produces:
  * docs/diagrams/room-state-machine.mmd   (Mermaid, all 8 states + triggers)
  * docs/diagrams/room-swimlane.mmd        (Mermaid, 6-lane swimlane)
  * docs/diagrams/room-parallel.mmd        (Mermaid, 3 parallel scenarios)
  * docs/diagrams/room-state-machine.png   (matplotlib PNG with CJK font)
  * docs/diagrams/room-swimlane.png
  * docs/diagrams/room-swimlane.pdf        (PDF export)
"""
from __future__ import annotations

import os

from .model import STATES, TRANSITIONS, ROLES, STATE_LABEL, ROLE_NAME
from .bpmn import ROLE_TASKS, PARALLEL_SCENARIOS

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    r"C:\Windows\Fonts\simsun.ttc",
    r"C:\Windows\Fonts\Deng.ttf",
]


def _mermaid_state():
    lines = ["stateDiagram-v2"]
    for code, label in STATES:
        lines.append("    %s : %s" % (code, label))
    lines.append("    [*] --> VACANT")
    lines.append("    VACANT --> [*]")
    for t in TRANSITIONS:
        lines.append("    %s --> %s : %s" % (t["frm"], t["to"], t["trigger"]))
    return "\n".join(lines) + "\n"


def _mermaid_swimlane():
    lines = ["flowchart LR"]
    for rid, rname in ROLES:
        lines.append("    subgraph %s[%s]" % (rid, rname))
        for i, task in enumerate(ROLE_TASKS[rid], start=1):
            lines.append("        %s_%d[%s]" % (rid, i, task))
        lines.append("    end")
    lines.append("    platform_1 -. 系统自动 .-> platform_3")
    return "\n".join(lines) + "\n"


def _mermaid_parallel():
    lines = ["flowchart TD"]
    for zh, code, rooms in PARALLEL_SCENARIOS:
        lines.append("    subgraph %s[%s 场景]" % (code, zh))
        lines.append("        %s_split{{并行拆分}}" % code)
        lines.append("        %s_join{{并行汇合}}" % code)
        for i, room in enumerate(rooms, start=1):
            lines.append("        %s_room%d[%s变更]" % (code, i, room))
            lines.append("        %s_split --> %s_room%d" % (code, code, i))
            lines.append("        %s_room%d --> %s_join" % (code, i, code))
        lines.append("    end")
    return "\n".join(lines) + "\n"


def _fontprop():
    from matplotlib import font_manager
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            return font_manager.FontProperties(fname=path)
    return None


def _circular_layout():
    import math
    pos = {}
    n = len(STATES)
    for i, (code, _) in enumerate(STATES):
        ang = 2 * math.pi * i / n
        pos[code] = (math.cos(ang), math.sin(ang))
    return pos


def _png_state(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fp = _fontprop()
    pos = _circular_layout()
    fig, ax = plt.subplots(figsize=(13, 10))
    ax.set_xlim(-1.6, 1.6)
    ax.set_ylim(-1.5, 1.5)
    ax.axis("off")

    for code, label in STATES:
        x, y = pos[code]
        ax.add_patch(plt.Circle((x, y), 0.17, fill=True, fc="#eef4ff",
                                ec="#2b5dab", lw=1.8, zorder=2))
        ax.text(x, y, label, ha="center", va="center", fontsize=11,
                fontproperties=fp, zorder=3, wrap=True)

    for t in TRANSITIONS:
        x1, y1 = pos[t["frm"]]
        x2, y2 = pos[t["to"]]
        color = "#c0392b" if t["trigger_type"] == "timer" else "#555555"
        style = "--" if t["trigger_type"] == "timer" else "-"
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>", color=color,
                                    lw=1.2, linestyle=style,
                                    shrinkA=17, shrinkB=17),
                    zorder=1)
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        ax.text(mx, my, t["trigger"], fontsize=6.5, fontproperties=fp,
                color=color, ha="center", va="center", zorder=4,
                bbox=dict(fc="white", ec="none", alpha=0.75, pad=0.5))

    ax.set_title("房间工位房态状态机（8 个房态，虚线=定时事件）",
                 fontsize=15, fontproperties=fp)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def _png_swimlane(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fp = _fontprop()
    n = len(ROLES)
    fig, ax = plt.subplots(figsize=(13, 2.2 * n + 1))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, n)
    ax.axis("off")
    for i, (rid, rname) in enumerate(ROLES):
        y = n - i - 1
        ax.add_patch(plt.Rectangle((0, y), 10, 1, fill=True,
                                   fc="#f7f9fc" if i % 2 == 0 else "#ffffff",
                                   ec="#2b5dab", lw=1.2))
        ax.text(0.15, y + 0.5, rname, fontsize=11, fontproperties=fp,
                va="center", ha="left", weight="bold")
        tasks = ROLE_TASKS[rid]
        for j, task in enumerate(tasks):
            x = 1.8 + j * 2.7
            fc = "#ffe8cc" if rid == "platform" else "#dbe9ff"
            ax.add_patch(plt.Rectangle((x, y + 0.22), 2.3, 0.56, fill=True,
                                       fc=fc, ec="#2b5dab", lw=1.0))
            ax.text(x + 1.15, y + 0.5, task, fontsize=8.5,
                    fontproperties=fp, ha="center", va="center")
    ax.set_title("房态变更申请与确认泳道图（橙色=系统自动变更）",
                 fontsize=14, fontproperties=fp)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def _pdf_swimlane(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fp = _fontprop()
    n = len(ROLES)
    fig, ax = plt.subplots(figsize=(13, 2.2 * n + 1))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, n)
    ax.axis("off")
    for i, (rid, rname) in enumerate(ROLES):
        y = n - i - 1
        ax.add_patch(plt.Rectangle((0, y), 10, 1, fill=True,
                                   fc="#f7f9fc" if i % 2 == 0 else "#ffffff",
                                   ec="#2b5dab", lw=1.2))
        ax.text(0.15, y + 0.5, rname, fontsize=11, fontproperties=fp,
                va="center", ha="left", weight="bold")
        for j, task in enumerate(ROLE_TASKS[rid]):
            x = 1.8 + j * 2.7
            fc = "#ffe8cc" if rid == "platform" else "#dbe9ff"
            ax.add_patch(plt.Rectangle((x, y + 0.22), 2.3, 0.56, fill=True,
                                       fc=fc, ec="#2b5dab", lw=1.0))
            ax.text(x + 1.15, y + 0.5, task, fontsize=8.5,
                    fontproperties=fp, ha="center", va="center")
    ax.set_title("房态变更申请与确认泳道图（橙色=系统自动变更）",
                 fontsize=14, fontproperties=fp)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def _png_parallel(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fp = _fontprop()
    fig, ax = plt.subplots(figsize=(12, 3.4 * len(PARALLEL_SCENARIOS)))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 3.2 * len(PARALLEL_SCENARIOS))
    ax.axis("off")
    for si, (zh, code, rooms) in enumerate(PARALLEL_SCENARIOS):
        base = 3.2 * (len(PARALLEL_SCENARIOS) - si - 1)
        ax.text(0.2, base + 2.9, zh + "场景（并行网关）", fontsize=12,
                fontproperties=fp, weight="bold")
        ax.add_patch(plt.Rectangle((1.4, base + 0.9), 1.6, 1.4, fill=False,
                                   ec="#2b5dab", lw=1.6))
        ax.text(2.2, base + 1.6, "并行拆分", fontsize=9, fontproperties=fp,
                ha="center", va="center")
        ax.add_patch(plt.Rectangle((8.4, base + 0.9), 1.6, 1.4, fill=False,
                                   ec="#2b5dab", lw=1.6))
        ax.text(9.2, base + 1.6, "并行汇合", fontsize=9, fontproperties=fp,
                ha="center", va="center")
        ys = [base + 2.4, base + 0.8]
        for ri, room in enumerate(rooms):
            ax.add_patch(plt.Rectangle((4.4, ys[ri] - 0.4), 2.6, 0.9, fill=True,
                                       fc="#dbe9ff", ec="#2b5dab", lw=1.2))
            ax.text(5.7, ys[ri] + 0.05, room + "变更", fontsize=10,
                    fontproperties=fp, ha="center", va="center")
            ax.annotate("", xy=(4.4, ys[ri] + 0.05), xytext=(3.0, base + 1.6),
                        arrowprops=dict(arrowstyle="-|>", color="#555", lw=1.2))
            ax.annotate("", xy=(8.4, base + 1.6), xytext=(7.0, ys[ri] + 0.05),
                        arrowprops=dict(arrowstyle="-|>", color="#555", lw=1.2))
    ax.set_title("扩租/缩租/换房：并行网关表示两个房间同时变更",
                 fontsize=14, fontproperties=fp)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)

def render_all(diagrams_dir):
    os.makedirs(diagrams_dir, exist_ok=True)
    out = {}
    out["state_mmd"] = os.path.join(diagrams_dir, "room-state-machine.mmd")
    out["swimlane_mmd"] = os.path.join(diagrams_dir, "room-swimlane.mmd")
    out["parallel_mmd"] = os.path.join(diagrams_dir, "room-parallel.mmd")
    out["state_png"] = os.path.join(diagrams_dir, "room-state-machine.png")
    out["swimlane_png"] = os.path.join(diagrams_dir, "room-swimlane.png")
    out["swimlane_pdf"] = os.path.join(diagrams_dir, "room-swimlane.pdf")

    with open(out["state_mmd"], "w", encoding="utf-8") as f:
        f.write(_mermaid_state())
    with open(out["swimlane_mmd"], "w", encoding="utf-8") as f:
        f.write(_mermaid_swimlane())
    with open(out["parallel_mmd"], "w", encoding="utf-8") as f:
        f.write(_mermaid_parallel())
    out["parallel_png"] = os.path.join(diagrams_dir, "room-parallel.png")
    _png_state(out["state_png"])
    _png_swimlane(out["swimlane_png"])
    _pdf_swimlane(out["swimlane_pdf"])
    _png_parallel(out["parallel_png"])
    return out
