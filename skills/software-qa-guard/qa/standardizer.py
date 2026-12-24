"""M-Q3 — Standardizer (software-qa-guard).

Estandariza estructura y reproducibleidad de proyectos genéricos y emite
payload SOC-1 (modulos:["M-Q3"]) para que ui-ux/mipa apliquen. No rediseña
UI ni redacta prompts.

API:
  structure_checks(project) -> dict
  integrity_check(project) -> dict
  standardize(project) -> dict {"results":..., "soc1_payload":...}
  soc1_payload(project, results) -> dict
  REQUIRED_MARKERS, POLLUTION_PATTERNS
"""
from __future__ import annotations

import json
import sys
import os
import re

from ._qa_interop import contract

_c = contract()

REQUIRED_MARKERS = {
    "readme": ["README.md", "README.txt", "README.rst"],
    "vcs": [".gitignore"],
    "tests": ["tests"],
    "deps": ["pyproject.toml", "requirements.txt", "package.json", "Cargo.toml", "go.mod"],
    "ci": [".github"],
}

POLLUTION_PATTERNS = [
    re.compile(r"^_.*\.(txt|log)$"),
    re.compile(r"^tmp[0-9A-Za-z_]*\.(txt|log)$"),
    re.compile(r"^temp_.*"),
]


def _findings(project):
    try:
        from . import finding_registry
        return finding_registry.findings(project)
    except Exception as e:
        print(f"[qa] WARNING: findings.json no legible: {e}", file=sys.stderr)
        return []


def structure_checks(project):
    checks = []
    for name, markers in REQUIRED_MARKERS.items():
        hit = next((m for m in markers if os.path.exists(os.path.join(project, m))), None)
        checks.append({"id": name, "pass": hit is not None, "detail": hit or f"esperado: {', '.join(markers)}"})
    pollution = []
    try:
        for fn in os.listdir(project):
            p = os.path.join(project, fn)
            if os.path.isfile(p) and any(rx.search(fn) for rx in POLLUTION_PATTERNS):
                pollution.append(fn)
    except OSError:
        pass
    passed = sum(1 for c in checks if c["pass"])
    return {"checks": checks, "root_pollution": pollution, "score": passed / len(checks)}


def integrity_check(project):
    issues = []
    fs = _findings(project)
    for f in fs:
        ih = f.get("input_hash") or ""
        if ih and not _HEXRE.fullmatch(ih):
            issues.append(f"{f['id']}: input_hash no sha256")
    if not os.path.exists(os.path.join(project, "skill_state", "interop_state.json")):
        issues.append("sin interop_state.json (estado interop no inicializado)")
    state = _c.load_state(project)
    if state.get("schema") not in ("universal-state/2.0", "universal-state/2.1", "universal-state/2.2"):
        issues.append(f"esquema interop desconocido: {state.get('schema')}")
    total = max(1, len(fs) + 1)
    return {"findings": len(fs), "issues": issues, "score": round((total - len(issues)) / total, 3)}


_HEXRE = re.compile(r"^[0-9a-f]{64}$")


def soc1_payload(project, results):
    path = os.path.join(project, "qa", "structure.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    _c.atomic_write(path, json.dumps(results, indent=2, ensure_ascii=False) + "\n")
    digest = _c.sha256_file(path)
    return {
        "type": "handoff",
        "intent": f"Estandarización de estructura y reproducibleidad: {os.path.basename(project)}",
        "modulos": ["M-Q3"],
        "artifacts": {"qa/structure.json": {"sha256": digest, "hash_ref": f"hash://{digest}"}},
        "evidence": [{"type": "script", "cmd": "python verify_contract.py"}],
        "findings": [{"id": f["id"], "status": f["status"], "severity": f["severity"]} for f in _findings(project)],
        "status": "ok",
        "results": results,
    }


def standardize(project):
    results = {
        "project": os.path.basename(os.path.normpath(project)),
        "structure": structure_checks(project),
        "integrity": integrity_check(project),
    }
    return {"results": results, "soc1_payload": soc1_payload(project, results)}
