"""M-M4 — Design Brief Emitter (mipa).

Sintetiza Research + QA en un brief que UI consume sin re-abrir analisis.
Idempotente por contenido (mismo hash -> reutiliza el archivo).

API:
  emit_brief(objective, research=None, qa_findings=None, requirements=None, out_dir=None)
"""
from __future__ import annotations

import hashlib
import os

BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "state", "briefs")


def _as_list(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def emit_brief(objective: str, research=None, qa_findings=None, requirements=None,
               out_dir=None) -> dict:
    out_dir = out_dir or BASE
    lines = [f"# Design Brief", "", f"_Objetivo: {objective.strip()}_", "",
             "## Síntesis de research", ""]
    lines += [f"- {item}" for item in _as_list(research)] or ["- (sin síntesis de research)"]
    lines += ["", "## Hallazgos QA", ""]
    lines += [f"- {f}" for f in _as_list(qa_findings)] or ["- (sin hallazgos QA)"]
    lines += ["", "## Requisitos", ""]
    lines += [f"- {r}" for r in _as_list(requirements)] or ["- (sin requisitos)"]
    lines += ["", "## Criterios de éxito", "",
              "- El brief se consume sin re-abrir análisis.",
              "- Cada punto trazable a referencia hash:// o a intent id.", ""]
    body = "\n".join(lines).encode("utf-8")
    digest = hashlib.sha256(body).hexdigest()
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"brief_{digest[:16]}.md")
    if os.path.exists(path):
        return {"path": path, "sha256": digest, "hash_ref": f"hash://{digest}", "reused": True}
    with open(path, "w", encoding="utf-8") as f:
        f.write(body.decode("utf-8"))
    return {"path": path, "sha256": digest, "hash_ref": f"hash://{digest}", "reused": False}
