"""M-Q1 — Finding Registry (software-qa-guard).

Hallazgos de QA persistidos en <proyecto>/qa/findings.json con id,
severidad 0-3, repro, artefactos con hash y deduplicación por
(area + resumen + input_hash). Re-validación solo si cambia el input
(comportamiento idempotente).

API:
  record(project, *, area, summary, repro=None, severity=2,
         input_hash=None, artifacts=None, signal=None) -> dict
  load(project) -> dict
  findings(project) -> list[dict]
  close(project, finding_id, verification) -> dict
  reopen(project, finding_id, reason) -> dict
  stats(project) -> dict
"""
from __future__ import annotations

import json
import os

from ._qa_interop import contract

_c = contract()
SEV_MAX = 3


def _findings_path(project):
    return os.path.join(project, "qa", "findings.json")


def load(project):
    path = _findings_path(project)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {"schema": "qa-findings/1.0", "findings": []}


def _save(project, data):
    path = _findings_path(project)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    _c.atomic_write(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def _norm(text):
    return (text or "").strip().lower()


def _new_id(data):
    used = {f["id"] for f in data["findings"]}
    n = len(data["findings"]) + 1
    while True:
        fid = f"FQ-{n:04d}"
        if fid not in used:
            return fid
        n += 1


def record(project, *, area, summary, repro=None, severity=2, input_hash=None, artifacts=None, signal=None):
    data = load(project)
    key = (_norm(area), _norm(summary), _norm(input_hash))
    for f in data["findings"]:
        if (_norm(f.get("area")), _norm(f.get("summary")), _norm(f.get("input_hash"))) == key:
            return f  # idempotente: mismo input devuelve el mismo hallazgo
    finding = {
        "id": _new_id(data),
        "ts": _c.utc(),
        "area": _norm(area) or "qa",
        "summary": (summary or "").strip(),
        "severity": max(0, min(SEV_MAX, int(severity))),
        "status": "open",
        "repro": (repro or "").strip(),
        "input_hash": _norm(input_hash),
        "artifacts": dict(artifacts or {}),
        "signal": _norm(signal) or None,
    }
    data["findings"].append(finding)
    _save(project, data)
    digest = _c.sha256_file(_findings_path(project))
    _c.append_event(project, {
        "type": "qa_finding",
        "intent": finding["summary"],
        "modulos": ["M-Q1"],
        "artifacts": {"qa/findings.json": {"sha256": digest, "hash_ref": f"hash://{digest}"}},
        "evidence": [{"type": "script", "cmd": "python verify_contract.py"}],
        "findings": [{"id": finding["id"], "status": "open", "severity": finding["severity"]}],
        "status": "ok",
    })
    return finding


def close(project, finding_id, verification):
    data = load(project)
    for f in data["findings"]:
        if f["id"] == finding_id:
            if f["status"] == "closed":
                return f
            f["status"] = "closed"
            f["closed_ts"] = _c.utc()
            f["verification"] = {"cmd": verification}
            _save(project, data)
            digest = _c.sha256_file(_findings_path(project))
            _c.append_event(project, {
                "type": "qa_finding_closed",
                "intent": f"cerrar {finding_id}",
                "modulos": ["M-Q1"],
                "artifacts": {"qa/findings.json": {"sha256": digest, "hash_ref": f"hash://{digest}"}},
                "evidence": [{"type": "script", "cmd": "python verify_contract.py"}],
                "findings": [{"id": finding_id, "status": "closed"}],
                "status": "ok",
            })
            return f
    raise KeyError(f"hallazgo {finding_id} no encontrado")


def reopen(project, finding_id, reason):
    data = load(project)
    for f in data["findings"]:
        if f["id"] == finding_id:
            f["status"] = "open"
            f.pop("closed_ts", None)
            f.pop("verification", None)
            f["reopened_ts"] = _c.utc()
            f["reopen_reason"] = reason
            _save(project, data)
            return f
    raise KeyError(f"hallazgo {finding_id} no encontrado")


def findings(project):
    return load(project)["findings"]


def stats(project):
    fs = findings(project)
    out = {"total": len(fs), "open": 0, "closed": 0, "by_severity": {}}
    for f in fs:
        out[f["status"]] += 1
        out["by_severity"][f["severity"]] = out["by_severity"].get(f["severity"], 0) + 1
    return out
