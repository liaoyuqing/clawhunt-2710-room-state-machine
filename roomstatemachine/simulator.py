"""A small runtime simulator for the room state machine.

Used both by the demo CLI and by pytest to prove that illegal transitions are
rejected (defensive behaviour) and that the two timer-driven transitions can
be triggered as scheduled events.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from .model import STATES, TRANSITIONS, ROLE_NAME

STATE_CODES = {code for code, _ in STATES}


class IllegalTransition(Exception):
    pass


class RoomStateMachine:
    def __init__(self, room_no):
        self.room_no = room_no
        self.state = "VACANT"
        self._pre_maintenance_state = None
        self.log = []

    def _find(self, to, role):
        for t in TRANSITIONS:
            if t["frm"] != self.state or t["to"] != to:
                continue
            if role == "system":
                if t["system_auto"]:
                    return t
            elif role in t["roles"]:
                return t
        return None

    def fire(self, to, role, reason="", related_ref="", changed_at=None):
        if to not in STATE_CODES:
            raise IllegalTransition("unknown target state: %s" % to)
        t = self._find(to, role)
        if t is None:
            raise IllegalTransition(
                "illegal transition %s -> %s by role %s"
                % (self.state, to, ROLE_NAME.get(role, role))
            )
        frm = self.state
        if to == "MAINTENANCE":
            self._pre_maintenance_state = frm
        if frm == "MAINTENANCE" and self._pre_maintenance_state is not None:
            expected = self._pre_maintenance_state
            if to != expected:
                raise IllegalTransition(
                    "maintenance restore must return to %s" % expected
                )
            self._pre_maintenance_state = None
        self.state = to
        entry = {
            "room_no": self.room_no,
            "from_state": frm,
            "to_state": to,
            "reason": reason,
            "related_ref": related_ref,
            "role": "system" if role == "system" else ROLE_NAME.get(role, role),
            "trigger": t["trigger"],
            "changed_at": (changed_at or datetime(2026, 1, 1, 9, 0, 0)).isoformat(),
        }
        self.log.append(entry)
        return entry


def reservation_expiry_due(reserved_at, now=None, days=7):
    """AC2: reservation auto-release is due after 7 days (timer event)."""
    now = now or datetime.now()
    return now >= reserved_at + timedelta(days=days)


def expiry_mark_due(contract_end, now=None, days=90):
    """AC2: mark 即将到期 at contract_end - 90 days (timer event)."""
    now = now or datetime.now()
    return now >= contract_end - timedelta(days=days)
