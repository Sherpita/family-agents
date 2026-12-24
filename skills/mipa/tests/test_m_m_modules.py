"""Tests de los módulos M-M1..M-M4 de mipa.

Ejecución: python mipa\tests\test_m_m_modules.py
"""
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_ROOT))

from mipa import intent_ledger as il
from mipa import prompt_refiner as pr
from mipa import conflict_resolver as cr
from mipa import design_brief as db


class TestIntentLedger(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        il.BASE = str(Path(tmp.name) / "intents.json")

    def test_register_and_idempotent_version(self):
        a = il.register_intent("Brief de diseño para panel", guardrails=["WCAG AA"],
                               success_criteria=["verificado por ejecución"])
        b = il.register_intent("Brief de diseño para panel", guardrails=["WCAG AA"],
                               success_criteria=["verificado por ejecución"])
        self.assertEqual(a["id"], b["id"])          # misma intent -> idempotencia
        self.assertEqual(b["version"], 2)           # ... y sube version

    def test_validate(self):
        bad = il.register_intent("x", guardrails=[], success_criteria=[])
        self.assertFalse(il.validate_intent(bad)["ok"])
        good = il.register_intent("y", guardrails=["g"], success_criteria=["c"])
        self.assertTrue(il.validate_intent(good)["ok"])

    def test_search_and_stats(self):
        il.register_intent("Cache de fuentes", success_criteria=["c"])
        self.assertEqual(len(il.search("cache")), 1)
        self.assertEqual(il.stats()["count"], 1)


class TestPromptRefiner(unittest.TestCase):
    def test_refine_checklist_complete(self):
        spec = pr.refine("Mejorar el panel de settings", entradas=["tokens"],
                         guardrails=["sin colores hardcodeados"])
        self.assertEqual(pr.checklist(spec), [])
        self.assertIn("reproducible", spec["criterio_exito"])

    def test_soc1_payload(self):
        spec = pr.refine("hola")
        p = pr.soc1_payload(spec)
        self.assertEqual(p["modulos"], ["M2"])
        self.assertTrue(p["artifacts"]["prompt"]["hash_ref"].startswith("hash://"))

    def test_refine_prompt_structure(self):
        spec = pr.refine("x", entradas=["a"], guardrails=["b"])
        self.assertIn("- a", spec["prompt_refinado"])
        self.assertIn("Guardrails:", spec["prompt_refinado"])
        self.assertIn("Criterio de éxito:", spec["prompt_refinado"])


class TestConflictResolver(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        cr.LOCK_DIR = str(Path(tmp.name) / "locks")

    def test_detect_conflict(self):
        reqs = [{"skill": "software-qa-guard", "intent": "brief X"},
                {"skill": "ui-ux-pro-max", "intent": "brief X"}]
        c = cr.detect(reqs)
        self.assertEqual(len(c), 1)
        self.assertEqual(sorted(c[0]["skills"]), sorted([r["skill"] for r in reqs]))

    def test_resolve_owns_and_locks(self):
        reqs = [{"skill": "ui-ux-pro-max", "intent": "brief X"},
                {"skill": "software-qa-guard", "intent": "brief X"}]
        r = cr.resolve(reqs)
        self.assertEqual(r["ownership"]["brief x"], "ui-ux-pro-max")  # primera gana
        self.assertEqual(len(r["locks"]), 1)
        # lock activo: otro no puede tomarlo hasta expirar (24h)
        self.assertFalse(cr.acquire_lock("mipa-brief x", owner="otra-skill"))
        self.assertTrue(cr.release_lock("mipa-brief x"))
        self.assertTrue(cr.acquire_lock("mipa-brief x", owner="otra-skill"))


class TestDesignBrief(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.out = str(Path(tmp.name) / "briefs")

    def test_emit_and_idempotent(self):
        r1 = db.emit_brief("Panel settings", research=["s1"], qa_findings=["f1"],
                           requirements=["r1"], out_dir=self.out)
        self.assertFalse(r1["reused"])
        self.assertTrue(r1["hash_ref"].startswith("hash://"))
        self.assertTrue(Path(r1["path"]).exists())
        r2 = db.emit_brief("Panel settings", research=["s1"], qa_findings=["f1"],
                           requirements=["r1"], out_dir=self.out)
        self.assertTrue(r2["reused"])            # mismo contenido -> reutiliza
        self.assertEqual(r2["sha256"], r1["sha256"])

    def test_empty_sources_sections(self):
        r = db.emit_brief("Sin fuentes", out_dir=self.out)
        text = Path(r["path"]).read_text(encoding="utf-8")
        self.assertIn("(sin síntesis de research)", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
