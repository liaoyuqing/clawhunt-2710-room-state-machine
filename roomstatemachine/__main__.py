"""Command entry points used by README and the acceptance checks.

    python -m roomstatemachine build   # generate BPMN + diagrams + docs
    python -m roomstatemachine check   # validate generated BPMN XML
    python -m roomstatemachine demo    # run a small state-machine simulation
"""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def cmd_build():
    from .bpmn import write_bpmn
    from .render import render_all
    from .docs import write_docs

    bpmn_path = os.path.join(ROOT, "docs", "bpmn", "room-state-machine.bpmn")
    os.makedirs(os.path.dirname(bpmn_path), exist_ok=True)
    write_bpmn(bpmn_path)
    print("BPMN written:", os.path.relpath(bpmn_path, ROOT))
    out = render_all(os.path.join(ROOT, "docs", "diagrams"))
    for k, v in out.items():
        print("diagram written:", k, "->", os.path.relpath(v, ROOT))
    write_docs(ROOT)
    print("docs written: permission matrix + change-log fields + step table")
    return 0


def cmd_check():
    from .checks import main as checks_main
    bpmn_path = os.path.join(ROOT, "docs", "bpmn", "room-state-machine.bpmn")
    return checks_main([bpmn_path])


def cmd_demo():
    from .simulator import RoomStateMachine, IllegalTransition
    m = RoomStateMachine("R-A-101")
    print("开始:", m.state)
    m.fire("RESERVED", "investment", reason="会员预留", related_ref="REQ-0001")
    m.fire("SIGNED_PENDING_MOVEIN", "member_manager", reason="签约", related_ref="HT-0001")
    m.fire("LEASED", "front_desk", reason="入驻", related_ref="HT-0001")
    m.fire("EXPIRING", "system", reason="到期前90天自动标记")
    print("当前:", m.state)
    for e in m.log:
        print("  ", e["from_state"], "->", e["to_state"], "|", e["trigger"], "|", e["role"])
    try:
        m.fire("VACANT", "investment", reason="非法直跳")
    except IllegalTransition as exc:
        print("拒绝非法转换:", exc)
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv[0] if argv else "build"
    if cmd == "build":
        return cmd_build()
    if cmd == "check":
        return cmd_check()
    if cmd == "demo":
        return cmd_demo()
    print("unknown command:", cmd)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
