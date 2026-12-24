"""Tests de hygiene.py quarantine-tmp (§20 skills temporales expiradas) — Tier 2c 2026-12-22.

Fixture temporal aislada (tempfile); no tocan proyectos reales ni skills del canon.
Ejecutable: python tests/test_hygiene_tmp_quarantine.py  (o pytest tests/)
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import shutil
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("hygiene", os.path.join(ROOT, "interop", "hygiene.py"))
hygiene = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hygiene)

PAST = "2020-01-01"
FUTURE = "2099-01-01"


def mk_skill(proj, name, temporary=True, expires=None, body="cuerpo"):
    d = os.path.join(proj, "skills", name)
    os.makedirs(d, exist_ok=True)
    fm = ["---", f"name: {name}", "version: 0.0.1", "description: fixture"]
    if temporary:
        fm.append("temporary: true")
    if expires:
        fm.append(f"tmp-expires: {expires}")
    fm.append("---")
    with open(os.path.join(d, "SKILL.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(fm) + f"\n\n# {name}\n\n{body}\n")
    return d


class TmpQuarantineTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="hygtmp_test_")
        self.proj = os.path.join(self.tmp, "proj")
        os.makedirs(os.path.join(self.proj, "skills"))
        self.cfg = hygiene.load_config(self.proj)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_cmd(self, fn, *a):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = fn(*a)
        return rc, buf.getvalue()

    def test_expired_double_gated_quarantined(self):
        expired = mk_skill(self.proj, "tmp-foo", expires=PAST)
        rc, out = self.run_cmd(hygiene.quarantine_tmp, self.proj, self.cfg, False)
        self.assertIn("TMPQ DRY-RUN matched=1", out)
        self.assertTrue(os.path.isdir(expired))  # dry-run no toca nada
        rc, out = self.run_cmd(hygiene.quarantine_tmp, self.proj, self.cfg, True)
        self.assertIn("TMPQ moved=1", out)
        self.assertFalse(os.path.exists(expired))
        qroot = os.path.join(self.proj, "skill_state", "quarantine")
        batches = os.listdir(qroot)
        man = json.load(open(os.path.join(qroot, batches[0], "manifest.json"), encoding="utf-8"))
        self.assertEqual(man["entries"][0]["rule"], f"dir:tmp-expirada:{PAST}")

    def test_not_expired_and_broken_gates_ignored(self):
        mk_skill(self.proj, "tmp-live", expires=FUTURE)      # no expirada
        mk_skill(self.proj, "tmp-broken", temporary=False)   # puerta rota (skill_audit la marca)
        mk_skill(self.proj, "tmp-noexp", expires=None)       # sin fecha (skill_audit la marca)
        mk_skill(self.proj, "estable")                       # skill normal
        rc, out = self.run_cmd(hygiene.quarantine_tmp, self.proj, self.cfg, True)
        self.assertIn("TMPQ moved=0", out)
        self.assertTrue(os.path.isdir(os.path.join(self.proj, "skills", "tmp-live")))
        self.assertTrue(os.path.isdir(os.path.join(self.proj, "skills", "estable")))
        self.assertTrue(os.path.isdir(os.path.join(self.proj, "skills", "tmp-broken")))

    def test_restore_returns_skill(self):
        expired = mk_skill(self.proj, "tmp-foo", expires=PAST)
        self.run_cmd(hygiene.quarantine_tmp, self.proj, self.cfg, True)
        self.assertFalse(os.path.exists(expired))
        self.run_cmd(hygiene.restore, self.proj, self.cfg)
        self.assertTrue(os.path.exists(os.path.join(expired, "SKILL.md")))

    def test_event_logged(self):
        mk_skill(self.proj, "tmp-foo", expires=PAST)
        self.run_cmd(hygiene.quarantine_tmp, self.proj, self.cfg, True)
        ev = os.path.join(self.proj, "skill_state", "events", "events.jsonl")
        lines = [json.loads(l) for l in io.open(ev, encoding="utf-8")]
        self.assertIn("hygiene_tmp_quarantine", [e["type"] for e in lines])


if __name__ == "__main__":
    unittest.main()
