import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


@pytest.fixture(scope="session")
def bpmn_path():
    """Build all artifacts once per test session and return the BPMN path."""
    from roomstatemachine.bpmn import write_bpmn
    from roomstatemachine.render import render_all
    from roomstatemachine.docs import write_docs

    docs = os.path.join(ROOT, "docs")
    bpmn = os.path.join(docs, "bpmn", "room-state-machine.bpmn")
    os.makedirs(os.path.dirname(bpmn), exist_ok=True)
    write_bpmn(bpmn)
    render_all(os.path.join(docs, "diagrams"))
    write_docs(ROOT)
    return bpmn
