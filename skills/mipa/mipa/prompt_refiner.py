"""M-M2 — Prompt Refiner (mipa).

Refina prompts con checklist unico (objetivo, entradas, guardrails,
criterio de exito) y emite payload SOC-1 con modulos:["M2"].

API:
  refine(raw, entradas=None, guardrails=None) -> dict (spec)
  checklist(spec) -> huecos
  soc1_payload(spec) -> dict
"""
from __future__ import annotations

import hashlib

CHECKLIST = ("objetivo", "entradas", "guardrails", "criterio_exito")
CRITERIO_DEFAULT = "El resultado es reproducible y verificable por ejecución."


def refine(raw: str, entradas=None, guardrails=None) -> dict:
    first_line = (raw or "").strip().splitlines()[0][:200] if (raw or "").strip() else ""
    return {
        "objetivo": first_line,
        "entradas": list(entradas or []),
        "guardrails": list(guardrails or []),
        "criterio_exito": CRITERIO_DEFAULT,
        "prompt_refinado": _build_prompt(raw, entradas, guardrails),
        "version": "1.0.0",
    }


def _build_prompt(raw: str, entradas, guardrails) -> str:
    lines = [raw or ""]
    if entradas:
        lines += ["", "Entradas:", *[f"- {e}" for e in entradas]]
    if guardrails:
        lines += ["", "Guardrails:", *[f"- {g}" for g in guardrails]]
    lines += ["", f"Criterio de éxito: {CRITERIO_DEFAULT}"]
    return "\n".join(lines)


def checklist(spec: dict) -> list:
    return [c for c in CHECKLIST if not spec.get(c)]


def soc1_payload(spec: dict) -> dict:
    digest = hashlib.sha256(spec["prompt_refinado"].encode("utf-8")).hexdigest()
    return {
        "type": "handoff",
        "intent": spec["objetivo"],
        "modulos": ["M2"],
        "artifacts": {"prompt": {"sha256": digest, "hash_ref": f"hash://{digest}"}},
        "evidence": [{"type": "script", "cmd": "python verify_contract.py"}],
        "findings": [],
        "status": "ok",
        "spec": spec,
    }
