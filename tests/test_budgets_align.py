# -*- coding: utf-8 -*-
"""Gate anti-deriva de presupuestos: CONTRACT §16 <-> seed.BUDGETS <-> cycle.budgets().

Idea (continuacion 17, 2026-12-22): la columna «Duro (gate)» del §16 del CONTRACT
fija STATUS_REPORT <= 4 KB y AGENTS <= 25 KB (log <= 200 KB en Objetivo); seed.BUDGETS
es la fuente de enforcement de los gates pero divergia (6/30 KB) y cycle.py ademas
duplicaba las cifras en un dict hardcoded. Resolucion: seed.BUDGETS espeja el §16
(el canon manda), cycle.py consume seed.BUDGETS sin copia, y este test compara los
tres para que la deriva no pueda volver a ocurrir en silencio.

Capas NO confundir (§21): el read_budget de hygiene es presupuesto de LECTURA
(re-enganche, aviso-no-gate, numeros mayores a proposito) — no se compara aqui.
"""
from __future__ import annotations

import importlib.util
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INTEROP = os.path.join(ROOT, "interop")
CONTRACT = os.path.join(INTEROP, "CONTRACT.md")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _section_16_hard_kb():
    """{fichero: KB_duro} parseado de la tabla del §16 del CONTRACT (fuente de gobierno)."""
    lines = open(CONTRACT, encoding="utf-8").read().splitlines()
    start = None
    for i, l in enumerate(lines):
        if re.match(r"^##\s*16[\.\s]", l):
            start = i
            break
    assert start is not None, "§16 no encontrado en CONTRACT.md (cambio de formato: actualizar test)"
    rows = {}
    for l in lines[start + 1:]:
        if re.match(r"^##\s", l):
            break
        if not l.startswith("|"):
            continue
        kbs = [int(m) for m in re.findall(r"<=\s*(\d+)\s*KB", l)]
        if not kbs:
            continue
        if "STATUS_REPORT.md" in l:
            rows["STATUS_REPORT.md"] = max(kbs)  # «Duro (gate)» = maximo de la fila
        elif "AGENTS.md" in l:
            rows["AGENTS.md"] = max(kbs)
        elif "Log de sesion" in l:
            rows["STATUS_LOG.md"] = max(kbs)
    return rows


class TestBudgetsAlign(unittest.TestCase):
    def setUp(self):
        self.seed = _load("seed_kit", os.path.join(INTEROP, "seed.py"))
        self.cycle = _load("cycle_kit", os.path.join(INTEROP, "cycle.py"))
        self.canon16 = _section_16_hard_kb()

    def test_contract16_parseada_completa(self):
        # Si el §16 cambia de forma, este test debe fallar alto (guardia viva).
        self.assertEqual(sorted(self.canon16),
                         ["AGENTS.md", "STATUS_LOG.md", "STATUS_REPORT.md"])

    def test_seed_espeja_contract16(self):
        for fn, kb in sorted(self.canon16.items()):
            self.assertEqual(
                self.seed.BUDGETS[fn], kb * 1024,
                "seed.BUDGETS[%s]=%d B diverge del §16 (%d KB): alinear al canon"
                % (fn, self.seed.BUDGETS[fn], kb))

    def test_cycle_consume_seed_sin_copia(self):
        # budgets() sobre ruta inexistente (sizes 0) devuelve los caps de seed.BUDGETS.
        caps = {name: cap for (name, _size, cap, _ok)
                in self.cycle.budgets(os.path.join(ROOT, "no_existe"))}
        self.assertEqual(caps, dict(self.seed.BUDGETS))

    def test_capas_no_invertidas(self):
        # El read_budget (§21, hygiene) es aviso-no-gate y debe ser MAYOR que el duro;
        # si se invirtiera, la capa de re-enganche estaria mal configurada.
        hy = _load("hygiene_kit", os.path.join(INTEROP, "hygiene.py"))
        cfg_kb = None
        for attr in ("DEFAULTS", "CONFIG_DEFAULTS", "DEFAULT_CONFIG"):
            d = getattr(hy, attr, None)
            if isinstance(d, dict) and "read_budget_kb" in d:
                cfg_kb = d["read_budget_kb"]
                break
        if cfg_kb is None:
            self.skipTest("hygiene: read_budget_kb no esta en constantes de modulo "
                          "(capa advisory; guardia por CONFIG en runtime)")
        for fn, hard in self.canon16.items():
            if fn in cfg_kb:
                # >= (no >): el log tiene read_budget == duro §16 a proposito;
                # lo que nunca debe ocurrir es la inversion (read < hard).
                self.assertGreaterEqual(cfg_kb[fn], hard,
                                       "read_budget de %s < duro §16: capas invertidas" % fn)


if __name__ == "__main__":
    unittest.main()
