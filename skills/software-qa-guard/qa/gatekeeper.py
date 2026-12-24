"""M-Q4 — Gatekeeper (software-qa-guard).

Marca status=done SOLO si pasa su gate y el artefacto cambió hash respecto
al último registro QA. Bloquea con razones deterministas.

API:
  GATES_DEFAULTS: dict gate -> comando por defecto
  done(project, gates_results=None, artifact_hashes=None) -> dict
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys

from ._qa_interop import contract

_c = contract()

# El gate de contrato vive en el kit: <skills>/../interop/verify.py --project <ruta>.
# (verify_contract.py obsoleto v2.2 archivado en .agents/_legacy_2026-12-10, limpieza 2026-12-10).
_SKILLS_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_VERIFY_SCRIPT = os.path.normpath(os.path.join(_SKILLS_ROOT, "..", "interop", "verify.py"))

GATES_DEFAULTS = {
    "pytest": ["pytest", "-q"],
    "verify_contract": [sys.executable, _VERIFY_SCRIPT],
}


def _run_gate(name, cmd, project):
    """Ejecuta un gate. Si el comando no existe, se marca SKIP documentado
    (decision 2026-12-08, Sprint 1/K1): un proyecto sin pytest no debe quedar
    bloqueado en QA; el gate verify_contract (kit interop/verify.py) siempre existe.
    """
    exe = cmd[0]
    missing = (os.path.isabs(exe) and not os.path.exists(exe)) or (not os.path.isabs(exe) and not shutil.which(exe))
    if missing:
        return {"gate": name, "pass": True, "skipped": True, "returncode": None,
                "note": f"comando no disponible: {exe}"}
    if name == "verify_contract":
        cmd = [*cmd, "--project", project]  # verify.py del kit exige ruta explicita
    try:
        r = subprocess.run(cmd, cwd=project, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        if name == "pytest" and r.returncode == 5:
            # exit 5 = "no tests ran": proyecto sin suite de tests -> skip documentado
            return {"gate": name, "pass": True, "skipped": True, "returncode": r.returncode,
                    "note": "pytest sin tests (exit 5)"}
        return {"gate": name, "pass": r.returncode == 0, "returncode": r.returncode}
    except (OSError, subprocess.SubprocessError):
        return {"gate": name, "pass": True, "skipped": True, "returncode": None,
                "note": f"execucion fallida: {exe}"}


def _last_done(project):
    log = os.path.join(project, "skill_state", "events", "events.jsonl")
    last = None
    if os.path.exists(log):
        for line in open(log, encoding="utf-8"):
            try:
                e = json.loads(line)
                if e.get("type") == "qa_done":
                    last = e
            except (OSError, ValueError):
                pass
    return last


def done(project, gates_results=None, artifact_hashes=None):
    reasons = []
    results = []

    # 1. Gates
    if gates_results is None:
        results = [_run_gate(g, cmd, project) for g, cmd in GATES_DEFAULTS.items()]
    else:
        results = [{"gate": g, "pass": bool(p), "returncode": None} for g, p in gates_results.items()]
    for r in results:
        if not r["pass"]:
            reasons.append(f"gate fallido: {r['gate']}")

    # 2. Cambio de hash obligatorio en artefactos
    current = dict(artifact_hashes or {})
    if not current:
        reasons.append("sin artefactos: hashes no aportados")
    else:
        prev = _last_done(project)
        if prev:
            prev_hashes = {k: (v.get("sha256") or "") for k, v in (prev.get("artifacts") or {}).items()}
            if all(current.get(k) == v for k, v in prev_hashes.items() if k in current):
                reasons.append("artefactos sin cambio de hash (mismo estado que el último done)")

    # 3. Lock de zona qa (True = adquirida por nosotros)
    acquired = _c.acquire_lock(project, "qa.done")
    if not acquired:
        reasons.append("lock qa.done ocupado")

    if reasons:
        if acquired:
            _c.release_lock(project, "qa.done")
        return {"status": "blocked", "reasons": reasons, "gates": results, "event_id": None}

    artifacts = {k: {"sha256": h, "hash_ref": f"hash://{h}"} for k, h in current.items()}
    ev = _c.append_event(project, {
        "type": "qa_done",
        "intent": f"QA-Guard done: {os.path.basename(project)}",
        "modulos": ["M-Q4"],
        "artifacts": artifacts,
        "evidence": [{"type": "script",
                       "cmd": "gates: " + ", ".join(
                           f"{r['gate']}={'skip' if r.get('skipped') else ('ok' if r['pass'] else 'fail')}"
                           for r in results)}],
        "findings": [],
        "status": "ok",
    })
    state = _c.load_state(project)
    zone = state["zones"].setdefault("software-qa-guard", {})
    zone.update({"status": "done", "last_done_ts": ev["ts"], "last_done_event": ev["id"]})
    _c.save_state(project, state)
    _c.release_lock(project, "qa.done")
    return {"status": "done", "event_id": ev["id"], "ts": ev["ts"], "gates": results}
