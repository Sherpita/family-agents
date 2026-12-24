"""Tests de rotation_proposals() de ensure.py (kit canon v0.9.1 - idea cont. 11,
actualizada cont. 15).

Cubre: (a) STATUS_LOG.md SOBRE -> propuesta con el comando exacto de archive.py
(dry-run con headroom; --apply solo con aprobacion del usuario, precedente P3);
(b) otros directores SOBRE -> propuesta con el comando exacto de curate.py plan
(dry-run con presupuesto del gate; apply --yes solo con aprobacion, canon-v0.9.1); (c) lineas sin
SOBRE / salida vacia -> sin propuestas; (d) funcion pura: no toca disco ni ejecuta.
Ejecutable: python tests/test_ensure_rotation.py  (o pytest tests/)
"""
from __future__ import annotations

import importlib.util
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INTEROP = os.path.join(ROOT, "interop")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ensure = _load("ensure_kit", os.path.join(INTEROP, "ensure.py"))

# Salida real de los gates de seed.py (formato "  FICHERO  X KB / Y KB ESTADO").
SEED_OUT = """== seed.py - adaptador de directores ==
proyecto: C:\\proj
-- Gates de presupuesto --
  STATUS_REPORT.md                      3 KB / 4 KB    OK
  AGENTS.md                            69 KB / 25 KB   SOBRE (x2.8)
  PROJECT_CONTEXT_ANCHOR.md             2 KB / 10 KB   OK
  STATUS_LOG.md                        214 KB / 200 KB SOBRE (x1.1)
"""


class TestRotationProposals(unittest.TestCase):
    def test_log_sobre_propone_archive_con_headroom(self):
        props = ensure.rotation_proposals(SEED_OUT, "C:\\proj", INTEROP)
        # Filtro por prefijo de tipo: la propuesta CURACION de otros directores
        # también MENCIONA STATUS_LOG.md (archive.py solo rota logs), así que
        # filtrar por substring daría falsos positivos.
        log_props = [p for p in props if p.startswith("ROTACION log:")]
        self.assertEqual(len(log_props), 1)
        p = log_props[0]
        self.assertIn("archive.py", p)
        self.assertIn("--headroom-kb 20", p)
        self.assertIn("dry-run", p)
        # Nunca propone el apply directo: --apply solo con aprobacion (P3).
        self.assertIn("--apply SOLO con aprobacion", p)

    def test_otros_directores_propone_curate_plan(self):
        props = ensure.rotation_proposals(SEED_OUT, "C:\\proj", INTEROP)
        cur = [p for p in props if p.startswith("CURACION: AGENTS.md")]
        self.assertEqual(len(cur), 1)
        p = cur[0]
        # canon-v0.9.1: cita el comando exacto de curate.py (idea cont. 14).
        self.assertIn("curate.py", p)
        self.assertIn("plan", p)
        self.assertIn("--strategy largest-first", p)
        # Presupuesto parseado del gate (25 KB en SEED_OUT = §16 duro).
        self.assertIn("--budget-kb 25", p)
        self.assertIn("aprobacion del usuario", p)
        self.assertIn("--yes SOLO con aprobacion", p)
        # No mezcla la propuesta de rotacion de log en directores no-log.
        self.assertNotIn("ROTACION", p)

    def test_curacion_budget_no_parseable_omite_flag(self):
        # Gate con presupuesto ilegible: la propuesta sigue existiendo y omite
        # --budget-kb (curate.py hara default a seed.BUDGETS).
        bad = "  DIRECTOR.md  99 KB / abc KB  SOBRE (x9.9)\n"
        props = ensure.rotation_proposals(bad, "C:\\proj", INTEROP)
        self.assertEqual(len(props), 1)
        self.assertIn("curate.py", props[0])
        self.assertNotIn("--budget-kb", props[0])

    def test_dos_sobre_dos_propuestas(self):
        props = ensure.rotation_proposals(SEED_OUT, "C:\\proj", INTEROP)
        self.assertEqual(len(props), 2)

    def test_sin_sobre_no_hay_propuestas(self):
        clean = "  STATUS_LOG.md  100 KB / 200 KB  OK\n"
        self.assertEqual(ensure.rotation_proposals(clean, "p"), [])
        self.assertEqual(ensure.rotation_proposals("", "p"), [])
        self.assertEqual(ensure.rotation_proposals(None, "p"), [])

    def test_funcion_pura_no_toca_disc(self):
        before = sorted(os.listdir(INTEROP))
        ensure.rotation_proposals(SEED_OUT, "C:\\noexiste", INTEROP)
        self.assertEqual(before, sorted(os.listdir(INTEROP)))


if __name__ == "__main__":
    unittest.main()
