"""M-Q2 — QA-VISUAL + RSC23 (software-qa-guard).

QA consume el artefacto UI/UX de ui-ux-pro-max y valida contra el estándar;
no rediseña UI. Incluye verificación de integridad de artefactos y
pre-vuelo RSC23 (comprobaciones deterministas y testeables).

API:
  verify_artifact(project, path, expected_sha256=None) -> dict
  visual_check(project, findings=None) -> dict
  pre_flight(project) -> dict
  SLOP_SIGNALS: dict id -> nombre (S01..S12)
"""
from __future__ import annotations

import os
import re

from ._qa_interop import contract

_c = contract()

SLOP_SIGNALS = {
    "S01": "Sin tema definido (diseño default)",
    "S02": "Mezcla de estilos sin sistema",
    "S03": "Sin contraste WCAG",
    "S04": "Sin estados de componentes",
    "S05": "Sin feedback visual de acciones",
    "S06": "Layout roto en pantallas pequeñas",
    "S07": "Sin jerarquía tipográfica",
    "S08": "Sin manejo de estados vacíos/error",
    "S09": "Navegación inconsistente",
    "S10": "Sin responsive design",
    "S11": "Micro-interacciones ausentes",
    "S12": "Duplicación de patrones de UI",
}

_HEXRE = re.compile(r"^[0-9a-f]{64}$")


def verify_artifact(project, path, expected_sha256=None):
    if not os.path.exists(path):
        return {"exists": False, "sha256": None, "ok": False, "reason": "fichero no existe"}
    digest = _c.sha256_file(path)
    if expected_sha256 and digest.lower() != expected_sha256.lower():
        return {"exists": True, "sha256": digest, "ok": False, "reason": "hash no coincide (artefacto alterado)"}
    return {"exists": True, "sha256": digest, "ok": True, "reason": None}


def visual_check(project, findings=None):
    from . import finding_registry
    if findings is None:
        findings = finding_registry.findings(project)
    signals = {sid: {"id": sid, "name": name, "open": 0, "max_severity": 0} for sid, name in SLOP_SIGNALS.items()}
    for f in findings:
        sid = (f.get("signal") or "").upper()
        if sid in signals and f["status"] == "open":
            signals[sid]["open"] += 1
            signals[sid]["max_severity"] = max(signals[sid]["max_severity"], int(f["severity"]))
    active = [s for s in signals.values() if s["open"] > 0]
    max_sev = max([s["max_severity"] for s in active], default=0)
    if not active:
        sloppiness = "none"
    elif max_sev >= 3 or len(active) >= 4:
        sloppiness = "heavy"
    elif max_sev <= 1:
        sloppiness = "light"
    else:
        sloppiness = "medium"
    return {
        "sloppiness": sloppiness,
        "signals": [signals[s] for s in sorted(signals) if signals[s]["open"] > 0],
        "open_findings": sum(1 for f in findings if f["status"] == "open"),
    }


def pre_flight(project):
    from . import finding_registry
    checks = []
    checks.append({"id": "proyecto_leible", "pass": os.path.isdir(project), "detail": "ruta de proyecto existe"})
    fs = finding_registry.findings(project)
    open_crit = [f["id"] for f in fs if f["status"] == "open" and f["severity"] >= 3]
    checks.append({"id": "sin_criticos_abiertos", "pass": not open_crit, "detail": f"criticos abiertos: {open_crit}"})
    lock_path = os.path.join(project, "skill_state", "locks", "qa.done.lock")
    checks.append({"id": "lock_qa_libre", "pass": not os.path.exists(lock_path), "detail": "lock qa.done no activo"})
    state = _c.load_state(project)
    checks.append({"id": "estado_interop", "pass": state.get("schema") in ("universal-state/2.0", "universal-state/2.1", "universal-state/2.2"), "detail": f"schema: {state.get('schema')}"})
    bad = [f["id"] for f in fs if f["status"] == "open" and f.get("input_hash") and not _HEXRE.fullmatch(f["input_hash"])]
    checks.append({"id": "input_hashes_validos", "pass": not bad, "detail": f"input_hash no sha256: {bad}"})
    return {"ready": all(c["pass"] for c in checks), "checks": checks}
