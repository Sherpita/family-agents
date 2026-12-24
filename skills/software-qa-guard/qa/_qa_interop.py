"""Resolución del núcleo compartido interop-kit.

Fuente única de verdad para las primitivas del contrato (estado, eventos,
locks, hashes, gate SOC-1): interop/contract.py de la raíz del canon (legado: skills/interop-kit). Los módulos M-Q
reutilizan esas funciones en vez de reimplementarlas (evitar divergencia).
"""
from __future__ import annotations

import importlib.util
import os

QA_ROOT = os.path.dirname(os.path.abspath(__file__))
SKILLS_ROOT = os.path.dirname(os.path.dirname(QA_ROOT))
CANON_ROOT = os.path.dirname(SKILLS_ROOT)
# Kit actual en la raíz del canon; legado pre-2026-12-10 en skills/interop-kit.
CONTRACT_PY = next(
    (p for p in (os.path.join(CANON_ROOT, "interop", "contract.py"),
                 os.path.join(SKILLS_ROOT, "interop-kit", "contract.py")) if os.path.exists(p)),
    None)

_contract = None


def contract():
    global _contract
    if _contract is None:
        if not CONTRACT_PY:
            raise FileNotFoundError("contract.py del kit interop no encontrado")
        spec = importlib.util.spec_from_file_location("interop_contract", CONTRACT_PY)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _contract = mod
    return _contract
