from __future__ import annotations

import importlib.util
from pathlib import Path

import memory_experiment as m

spec = importlib.util.spec_from_file_location("resume_v2", Path(__file__).resolve().parents[1] / "experiments" / "resume_confirm_v2.py")
resume = importlib.util.module_from_spec(spec)
spec.loader.exec_module(resume)


def rec(status, error="", traceback=""):
    return {"status": status, "error": error, "traceback": traceback}


def test_infrastructure_failures_are_rerun_generation_failures_are_kept():
    c = lambda r: resume.classify(r, m.is_network_failure)
    assert c(rec("complete")) == "complete"
    assert c(rec("running")) == "interrupted"
    assert c(rec("failed", "ClientError: 403 PERMISSION_DENIED. {'error': {'message': 'Spend cap breached'}}")) == "infrastructure"
    assert c(rec("failed", "ReadError: [Errno 104] Connection reset by peer")) == "infrastructure"
    assert c(rec("failed", "InfrastructureError: run degraded by infrastructure failure: statement not stored")) == "infrastructure"
    gen = "RuntimeError: Gemini did not produce a locally valid 6-domain batch after 3 attempts"
    assert c(rec("failed", gen, traceback='File "x.py", line 403, in f\n  429 things')) == "kept_failure"
