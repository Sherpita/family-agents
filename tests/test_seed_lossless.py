"""seed.py refresh sin perdidas y con idempotencia git (canon v0.6.4/v0.6.5).

Regresion del bug de perdida de datos: refresh_stub sobrescribia STATUS_REPORT.md
con el card cuando contenia STATE_CARD_MARKER, destruyendo el contenido de
sesion appendeado despues del card (descubierto 2026-12-22 en Muxeator; las 691
lineas de notas sobrevivieron solo por git). Regla: el contenido no canonico
appendeado se archiva en STATUS_LOG.md ANTES de sobrescribir; el contenido sin
marcador no se toca nunca; el dry-run no escribe.
"""
from __future__ import annotations

import importlib.util
import os
import shutil
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = os.path.join(ROOT, "interop", "seed.py")

spec = importlib.util.spec_from_file_location("seed_kit", SEED)
seed = importlib.util.module_from_spec(spec)
spec.loader.exec_module(seed)

FACTS = {"stack": "python", "tests": 3, "git": True}


class TestRefreshLossless(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="seed_lossless_")
        self.log_old = "x" * 2048
        with open(os.path.join(self.tmp, "STATUS_LOG.md"), "w", encoding="utf-8") as f:
            f.write("# log\n\n" + self.log_old + "\n")
        self.rep = os.path.join(self.tmp, "STATUS_REPORT.md")
        self.log = os.path.join(self.tmp, "STATUS_LOG.md")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_extra_archived_before_overwrite(self):
        nota = "\n\n---\n\n## Nota de sesion 2026-12-20 (fixture)\n\ncontenido que NO se puede perder\n"
        with open(self.rep, "w", encoding="utf-8", newline="\n") as f:
            f.write(seed.render_state_card(self.tmp, FACTS) + nota)
        msg, plan = seed.refresh_stub(self.tmp, FACTS, True)
        self.assertIn("extra archivados", msg)
        new_rep = open(self.rep, encoding="utf-8").read()
        self.assertNotIn("contenido que NO se puede perder", new_rep)
        self.assertIn(seed.STATE_CARD_MARKER, new_rep)
        log = open(self.log, encoding="utf-8").read()
        self.assertIn("contenido que NO se puede perder", log)
        self.assertIn("Recuperado de STATUS_REPORT.md", log)
        self.assertIn(self.log_old, log)

    def test_pure_card_does_not_touch_log(self):
        with open(self.rep, "w", encoding="utf-8", newline="\n") as f:
            f.write(seed.render_state_card(self.tmp, FACTS))
        before = open(self.log, encoding="utf-8").read()
        msg, plan = seed.refresh_stub(self.tmp, FACTS, True)
        self.assertNotIn("extra", msg)
        self.assertEqual(before, open(self.log, encoding="utf-8").read())
        self.assertIn(seed.STATE_CARD_MARKER, open(self.rep, encoding="utf-8").read())

    def test_user_content_untouched(self):
        user = "# Mi informe\n\n## Seccion propia\n\nno tocar\n"
        with open(self.rep, "w", encoding="utf-8", newline="\n") as f:
            f.write(user)
        res, plan = seed.refresh_stub(self.tmp, FACTS, True)
        self.assertIsNone(res)
        self.assertEqual(user, open(self.rep, encoding="utf-8").read())

    def test_dry_run_proposes_without_writing(self):
        nota = "\n\n## Nota extra\n\npendiente de archivar\n"
        with open(self.rep, "w", encoding="utf-8", newline="\n") as f:
            f.write(seed.render_state_card(self.tmp, FACTS) + nota)
        before_log = open(self.log, encoding="utf-8").read()
        msg, plan = seed.refresh_stub(self.tmp, FACTS, False)
        self.assertIn("irian al log", msg)
        self.assertEqual(before_log, open(self.log, encoding="utf-8").read())
        self.assertIn("pendiente de archivar", open(self.rep, encoding="utf-8").read())

    def test_card_without_footer_not_refreshed(self):
        # marcador presente pero sin pie canonico: forma no reconocida -> no tocar
        nofooter = ("# STATUS_REPORT.md\n\n> " + seed.STATE_CARD_MARKER + "\n\n"
                    "## Seccion del usuario\n\ncontenido\n")
        with open(self.rep, "w", encoding="utf-8", newline="\n") as f:
            f.write(nofooter)
        msg, plan = seed.refresh_stub(self.tmp, FACTS, True)
        self.assertIn("no se refresca", msg)
        self.assertEqual(nofooter, open(self.rep, encoding="utf-8").read())


class TestRefreshIdempotentGit(unittest.TestCase):
    """v0.6.5: el card NO se reescribe si solo cambia el timestamp (git-idempotencia).

    Bug registered 2026-12-22: refresh_stub re-renderizaba el card con utc() nuevo en
    cada ensure --apply -> el git de todo proyecto salia dirty en cada despliegue.
    Regla: se compara el card normalizado (_norm_card, timestamp ignorado); si es
    identico, no se escribe; si cambian los facts o el template, se reescribe."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="seed_idem_")
        with open(os.path.join(self.tmp, "STATUS_LOG.md"), "w", encoding="utf-8") as f:
            f.write("# log\n\n" + "x" * 2048 + "\n")
        self.rep = os.path.join(self.tmp, "STATUS_REPORT.md")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write_card(self, facts=None):
        with open(self.rep, "w", encoding="utf-8", newline="\n") as f:
            f.write(seed.render_state_card(self.tmp, facts or FACTS))

    def test_stable_card_not_rewritten(self):
        self._write_card()
        before = open(self.rep, encoding="utf-8").read()
        msg, plan = seed.refresh_stub(self.tmp, FACTS, True)
        self.assertIn("al dia", msg)
        self.assertEqual([], plan)
        # byte-idéntico: el timestamp viejo se conserva (no ensucia git)
        self.assertEqual(before, open(self.rep, encoding="utf-8").read())

    def test_facts_change_rewrites(self):
        self._write_card()
        msg, plan = seed.refresh_stub(
            self.tmp, {"stack": "python", "tests": 99, "git": True}, True)
        self.assertIn("refrescado", msg)
        self.assertEqual(["refrescar card"], plan)
        self.assertIn("- Ficheros de test detectados: 99",
                      open(self.rep, encoding="utf-8").read())

    def test_dry_run_mismo_criterio(self):
        self._write_card()
        before = open(self.rep, encoding="utf-8").read()
        msg, plan = seed.refresh_stub(self.tmp, FACTS, False)
        self.assertIn("al dia", msg)
        self.assertEqual([], plan)
        self.assertEqual(before, open(self.rep, encoding="utf-8").read())

    def test_stale_card_refreshed_once_then_stable(self):
        # card de template antiguo (sin la linea de timestamp): forma normalizada
        # distinta -> se refresca UNA vez y a partir de ai queda estable.
        stale = ("# STATUS_REPORT.md - Estado canonico\n\n> " + seed.STATE_CARD_MARKER +
                 "\n\n## Snapshot\n\n- Stack: python\n\n"
                 "seed.py (kit interop) separa estado de log, aplica presupuestos de tamano\n"
                 "y refresca este card de forma idempotente. Reversible via git.\n")
        with open(self.rep, "w", encoding="utf-8", newline="\n") as f:
            f.write(stale)
        msg, _ = seed.refresh_stub(self.tmp, FACTS, True)
        self.assertIn("refrescado", msg)
        self.assertIn("- Estado actualizado:", open(self.rep, encoding="utf-8").read())
        msg2, _ = seed.refresh_stub(self.tmp, FACTS, True)
        self.assertIn("al dia", msg2)

if __name__ == "__main__":
    unittest.main(verbosity=2)
