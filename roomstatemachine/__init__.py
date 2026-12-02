"""Room & workstation state machine generator/validator (order 2710).

Pure-Python artifact builder: it defines the room-state model, generates
BPMN 2.0 XML, drawio / Mermaid / PNG diagrams, and validates the generated
XML against the acceptance criteria.
"""

from .model import (
    STATES,
    ROLES,
    TRANSITIONS,
    CHANGE_LOG_FIELDS,
    EXPECTED,
    permission_matrix,
    legal_pairs,
    illegal_pairs,
    system_auto_transitions,
)

__all__ = [
    "STATES",
    "ROLES",
    "TRANSITIONS",
    "CHANGE_LOG_FIELDS",
    "EXPECTED",
    "permission_matrix",
    "legal_pairs",
    "illegal_pairs",
    "system_auto_transitions",
]
