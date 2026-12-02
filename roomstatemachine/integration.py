"""Interface stub for the S1-INT research/interview tool (dependency of 2710).

Per the requirement, the S1-INT dependency can be replaced by a stub/mock.
This module is the single integration point: when the real S1-INT service is
available, replace `S1IntClient` with an HTTP client keeping the same methods.

Contract (documented so the integrator knows the seam):
  fetch_interview_notes()  -> list[dict]; fields: room_no, note, source
  fetch_sop_cards()        -> list[dict]; fields: code, title, applies_to
The state machine consumes these to apply “以访谈纪要或 SOP 卡片为准修订并
标注修订来源”; nothing else in this repo talks to S1-INT.
"""
from __future__ import annotations


class S1IntStub:
    """Deterministic in-memory stub used by the demo/tests."""

    def __init__(self, notes=None, sop_cards=None):
        self._notes = notes or [
            {"room_no": "R-A-101", "note": "预留最长 7 天", "source": "SOP-预留-01"},
            {"room_no": "R-A-102", "note": "到期前 90 天提醒", "source": "SOP-到期-02"},
        ]
        self._sop = sop_cards or [
            {"code": "SOP-预留-01", "title": "预留管理", "applies_to": "RESERVED"},
            {"code": "SOP-到期-02", "title": "到期提醒", "applies_to": "EXPIRING"},
        ]

    def fetch_interview_notes(self):
        return list(self._notes)

    def fetch_sop_cards(self):
        return list(self._sop)
