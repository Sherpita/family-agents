"""Tests de curate.py (kit canon v0.9.0 — idea cont. 13-ter, HECHA).

Cubre: (a) split H2 sin pérdida + gate de presupuesto; (b) largest-first archiva hasta
caber y respeta --keep; (c) manual exige títulos únicos (desconocidos/ambiguos -> error);
(d) build_plan es puro (no toca disco); (e) apply e2e: pre-copia íntegra, archivo
verbatim, manifiesto sha256, no-pérdida, target reescrito con puntero; (f) apply sin
--yes se rehúsa (P3); (g) plan obsoleto (sha256 del target cambió) se rehúsa.
Ejecutable: python tests/test_curate.py  (o pytest tests/)
"""
from __future__ import annotations

import importlib.util
import json
import os
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INTEROP = os.path.join(ROOT, "interop")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


curate = _load("curate_kit", os.path.join(INTEROP, "curate.py"))

# ~1.8 KB: preamble ~30, Decisiones ~517, Ideas ~912, Historia ~312.
SAMPLE = (
    "# Título\n\nIntro del fichero.\n\n"
    "## Decisiones\n\n" + "d" * 500 + "\n\n"
    "## Ideas\n\n" + "i" * 900 + "\n\n"
    "## Historia\n\n" + "h" * 300 + "\n"
)


class TestSplit(unittest.TestCase):
    def test_split_verbatim(self):
        preamble, sections = curate.split_sections(SAMPLE)
        self.assertEqual(preamble + "".join(s["text"] for s in sections), SAMPLE)
        self.assertEqual([s["title"] for s in sections],
                         ["Decisiones", "Ideas", "Historia"])

    def test_split_sin_h2_error(self):
        with self.assertRaises(curate.CurateError):
            curate.split_sections("solo texto plano, sin encabezados\n")


class TestGate(unittest.TestCase):
    def test_status_line_ok_y_sobre(self):
        self.assertIn("OK", curate.status_line(1000, 2048))
        s = curate.status_line(3000, 1024)
        self.assertIn("SOBRE (x2.9)", s)


class TestPolítica(unittest.TestCase):
    def test_largest_first_archiva_hasta_caber(self):
        preamble, sections = curate.split_sections(SAMPLE)
        budget = 1600  # total ~1771 -> hay que archivar Ideas (~912)
        keep_idx, arch_idx = curate.choose_sections(
            preamble, sections, budget, "largest-first")
        arch_titles = {sections[i]["title"] for i in arch_idx}
        self.assertEqual(arch_titles, {"Ideas"})
        new_size = curate._bytes(preamble) + sum(
            curate._bytes(sections[i]["text"]) for i in keep_idx)
        self.assertLessEqual(new_size, budget)

    def test_largest_first_respeta_keep(self):
        preamble, sections = curate.split_sections(SAMPLE)
        budget = 600  # obliga a archivar Ideas + Historia; Decisiones protegida
        keep_idx, arch_idx = curate.choose_sections(
            preamble, sections, budget, "largest-first",
            keep_titles=["Decisiones"])
        arch_titles = {sections[i]["title"] for i in arch_idx}
        self.assertEqual(arch_titles, {"Ideas", "Historia"})
        self.assertIn(0, keep_idx)
        with self.assertRaises(curate.CurateError):
            curate.choose_sections(preamble, sections, budget, "largest-first",
                                   keep_titles=["NoExiste"])

    def test_manual_exacto(self):
        preamble, sections = curate.split_sections(SAMPLE)
        keep_idx, arch_idx = curate.choose_sections(
            preamble, sections, 1024, "manual", archive_titles=["Historia"])
        self.assertEqual({sections[i]["title"] for i in arch_idx}, {"Historia"})
        self.assertEqual(len(keep_idx), 2)

    def test_manual_titulo_desconocido_o_ambiguo_error(self):
        preamble, sections = curate.split_sections(SAMPLE)
        with self.assertRaises(curate.CurateError):
            curate.choose_sections(preamble, sections, 1024, "manual",
                                   archive_titles=["Bogus"])
        with self.assertRaises(curate.CurateError):
            curate.choose_sections(preamble, sections, 1024, "manual")  # sin lista
        doble = SAMPLE + "\n## Ideas\n\notra\n"
        preamble2, sections2 = curate.split_sections(doble)
        with self.assertRaises(curate.CurateError):
            curate.choose_sections(preamble2, sections2, 1024, "manual",
                                   archive_titles=["Ideas"])

    def test_strategy_desconocida_error(self):
        preamble, sections = curate.split_sections(SAMPLE)
        with self.assertRaises(curate.CurateError):
            curate.choose_sections(preamble, sections, 1024, "cualquier-cosa")


class TestPlanPuro(unittest.TestCase):
    def test_build_plan_no_toca_disco(self):
        plan = curate.build_plan(SAMPLE, r"C:\nope\noexiste\DOC.md", 1600)
        for p in (plan["archive_path"], plan["manifest_path"],
                  plan["pre_copy_path"]):
            self.assertFalse(os.path.exists(p))
        actions = {s["title"]: s["action"] for s in plan["sections"]}
        self.assertEqual(actions, {"Decisiones": "keep", "Ideas": "archive",
                                   "Historia": "keep"})
        self.assertEqual(plan["target_sha256"], curate._sha_text(SAMPLE))

    def test_build_plan_ya_cabe_error(self):
        with self.assertRaises(curate.CurateError):
            curate.build_plan(SAMPLE, r"C:\nope\DOC.md", 102400)


class TestApplyE2E(unittest.TestCase):
    def _plan(self, dirpath, budget=1600):
        target = os.path.join(dirpath, "DOC.md")
        with open(target, "w", encoding="utf-8", newline="") as f:
            f.write(SAMPLE)
        return target, curate.build_plan(
            SAMPLE, target, budget, "largest-first",
            archive_dir=os.path.join(dirpath, "archive"))

    def test_apply_no_perdida_y_puntero(self):
        with tempfile.TemporaryDirectory() as d:
            target, plan = self._plan(d)
            res = curate.apply_plan(plan, yes=True)
            self.assertTrue(res["ok"], res["errors"])
            self.assertLessEqual(res["new_size"], plan["budget_bytes"])
            # pre-copia íntegra
            with open(plan["pre_copy_path"], encoding="utf-8", newline="") as f:
                self.assertEqual(f.read(), SAMPLE)
            # archivo verbatim (Ideas presente, Decisiones NO)
            with open(plan["archive_path"], encoding="utf-8", newline="") as f:
                arc = f.read()
            self.assertIn("## Ideas\n\n" + "i" * 900, arc)
            self.assertNotIn("## Decisiones", arc)
            # manifiesto sha256 válido
            with open(plan["manifest_path"], encoding="utf-8") as f:
                man = json.load(f)
            with open(plan["archive_path"], "rb") as f:
                import hashlib
                self.assertEqual(man["archive_sha256"],
                                 hashlib.sha256(f.read()).hexdigest())
            self.assertEqual(man["verification"], "PASS")
            # nuevo target: keeps + puntero, Ideas fuera
            with open(target, encoding="utf-8", newline="") as f:
                new = f.read()
            self.assertIn("## Decisiones\n\n" + "d" * 500, new)
            self.assertIn("## Historia", new)
            self.assertIn("[curate", new)
            self.assertNotIn("i" * 900, new)

    def test_apply_sin_yes_rehusa(self):
        with tempfile.TemporaryDirectory() as d:
            target, plan = self._plan(d)
            with self.assertRaises(curate.CurateError) as ctx:
                curate.apply_plan(plan)
            self.assertIn("--yes", str(ctx.exception))

    def test_plan_obsoleto_rehusa(self):
        with tempfile.TemporaryDirectory() as d:
            target, plan = self._plan(d)
            with open(target, "a", encoding="utf-8", newline="") as f:
                f.write("## Extra\n\nx\n")
            with self.assertRaises(curate.CurateError) as ctx:
                curate.apply_plan(plan, yes=True)
            self.assertIn("OBSOLETO", str(ctx.exception))
            # el target no se ha tocado y no hay archivos de rotación
            self.assertFalse(os.path.exists(plan["archive_path"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
