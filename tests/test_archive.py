"""Tests de archive.py (rotacion STATUS_LOG) — canon-v0.6.1, 2026-12-18.

Cubre: direccion del recorte por presupuesto (las mas viejas por FECHA, no las
ultimas de la lista), retencion por fecha, proteccion de entradas sin fecha e
idempotencia. Fixture temporal aislada (tempfile); no tocan proyectos reales.
Ejecutable: python tests/test_archive.py  (o pytest tests/)
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location(
    "archive", os.path.join(ROOT, "interop", "archive.py"))
archive = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(archive)


def read(path):
    with io.open(path, encoding="utf-8") as f:
        return f.read()


def make_project(tmp, entries):
    """entries: lista de (fecha_o_None, tam_bytes). Escribe STATUS_LOG.md."""
    lines = ["# STATUS_LOG", "", "Preambulo de prueba.", ""]
    for d, size in entries:
        head = ("## %s — entrada %d" % (d, size)) if d else ("## Referencia %d" % size)
        body = ("cuerpo " * (size // 7)).ljust(size)
        lines.extend([head, body, ""])
    os.makedirs(tmp, exist_ok=True)
    with io.open(os.path.join(tmp, "STATUS_LOG.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def run_apply(tmp, budget, retention=90):
    old_argv, old_b = sys.argv, archive.load_budgets
    archive.load_budgets = lambda: budget
    sys.argv = [sys.argv[0], tmp, "--apply", "--retention-days", str(retention)]
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            rc = archive.main()
    finally:
        sys.argv, archive.load_budgets = old_argv, old_b
    return rc, buf.getvalue()


class TestArchive(unittest.TestCase):
    def test_budget_trims_oldest_not_last(self):
        """Log desordenado (lo mas nuevo al FINAL): el recorte archiva las
        mas viejas por fecha y conserva la nueva + las sin fecha."""
        with tempfile.TemporaryDirectory() as tmp:
            make_project(tmp, [
                ("2026-12-10", 900),
                ("2026-12-18", 900),
                ("2026-12-05", 900),
                (None, 900),
            ])
            rc, out = run_apply(tmp, budget=2400)
            self.assertEqual(rc, 0, out)
            live = read(os.path.join(tmp, "STATUS_LOG.md"))
            self.assertIn("2026-12-18", live)
            self.assertIn("Referencia 900", live)
            self.assertNotIn("2026-12-05", live)
            self.assertNotIn("2026-12-10", live)
            arch = os.path.join(tmp, "docs", "history", "archive", "STATUS_LOG_2026-12.md")
            self.assertTrue(os.path.exists(arch), out)
            a = read(arch)
            self.assertIn("2026-12-05", a)
            self.assertIn("2026-12-10", a)

    def test_retention_archives_old(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_project(tmp, [("2020-01-01", 100), ("2026-12-18", 100)])
            rc, out = run_apply(tmp, budget=1024 * 1024)
            self.assertEqual(rc, 0, out)
            live = read(os.path.join(tmp, "STATUS_LOG.md"))
            self.assertNotIn("2020-01-01", live)
            self.assertIn("2026-12-18", live)

    def test_nothing_to_rotate(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_project(tmp, [("2026-12-18", 100)])
            rc, out = run_apply(tmp, budget=1024 * 1024)
            self.assertEqual(rc, 0, out)
            self.assertIn("nada que rotar", out)

    def test_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_project(tmp, [("2026-12-05", 900), ("2026-12-10", 900), ("2026-12-18", 900)])
            run_apply(tmp, budget=2400)
            before = read(os.path.join(tmp, "STATUS_LOG.md"))
            rc, out = run_apply(tmp, budget=2400)
            after = read(os.path.join(tmp, "STATUS_LOG.md"))
            self.assertEqual(before, after)
            self.assertIn("nada que rotar", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
