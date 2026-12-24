"""Tests de integridad del kit (canon v0.6.4) — Tier 1 triaje 2026-12-22.

Cubre: (a) regex sync-sha de hooks.py (todos los formatos de pin CONTRACT),
(d) descubrimiento dinámico de SKILLS en contract.py (sin lista manual que diverja).
Fixture temporal aislada; no toca proyectos reales.
Ejecutable: python tests/test_kit_integrity.py  (o pytest tests/)
"""
from __future__ import annotations

import hashlib
import importlib.util
import os
import shutil
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INTEROP = os.path.join(ROOT, "interop")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


hooks = _load("hooks_kit", os.path.join(INTEROP, "hooks.py"))
contract = _load("contract_kit", os.path.join(INTEROP, "contract.py"))
with open(os.path.join(INTEROP, "CONTRACT.md"), "rb") as f:
    CANON_SHA = hashlib.sha256(f.read()).hexdigest()
OLD = "0" * 64


def _skill_md(body):
    return "---\nname: fixture\nversion: 0.0.1\n---\n\n" + body


PIN_FORMATS = {
    "std-line": "- SHA256 CONTRACT.md: `%s`\n" % OLD,
    "line-tilde": "- SHA256 ~/.agents/interop/CONTRACT.md: `%s`\n" % OLD,
    "line-abs": "- SHA256 C:\\Users\\x\\.agents/interop\\CONTRACT.md: `%s`\n" % OLD,
    "inline-abs": "El canónico es `C:\\x\\CONTRACT.md` (SHA256 `%s`).\n" % OLD,
    "multiline-tilde": "- El canónico es `~/.agents/interop/CONTRACT.md` (SHA256\n`%s`, v9.9.9).\n" % OLD,
}


class TestSyncShaFormats(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="kit_int_")
        self.canon = os.path.join(self.tmp, "skills")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write(self, name, body):
        d = os.path.join(self.canon, name)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "SKILL.md"), "w", encoding="utf-8") as f:
            f.write(_skill_md(body))

    def test_all_formats_synced(self):
        for name, body in PIN_FORMATS.items():
            self._write(name, body)
        msg = hooks.sync_sha(self.canon)
        self.assertIn("5 sincronizado(s)", msg)
        for name in PIN_FORMATS:
            with open(os.path.join(self.canon, name, "SKILL.md"), encoding="utf-8") as f:
                t = f.read()
            self.assertIn(CANON_SHA, t, "formato %s no sincronizado" % name)
            self.assertNotIn(OLD, t)

    def test_idempotent(self):
        self._write("std-line", PIN_FORMATS["std-line"])
        hooks.sync_sha(self.canon)
        msg = hooks.sync_sha(self.canon)
        self.assertIn("0 sincronizado(s)", msg)

    def test_tmp_skills_ignored(self):
        # §20: las skills temporales no reciben pins.
        self._write("tmp-basura", PIN_FORMATS["std-line"])
        hooks.sync_sha(self.canon)
        with open(os.path.join(self.canon, "tmp-basura", "SKILL.md"), encoding="utf-8") as f:
            self.assertIn(OLD, f.read())


class TestContractSkillsDiscovery(unittest.TestCase):
    def test_discovers_all_canon_skills(self):
        skills_dir = os.path.join(ROOT, "skills")
        expected = {d for d in os.listdir(skills_dir)
                    if not d.startswith((".", "tmp-"))
                    and os.path.isfile(os.path.join(skills_dir, d, "SKILL.md"))}
        self.assertEqual(set(contract.SKILLS), expected)

    def test_security_audit_included(self):
        # Regresión: security-audit (desde canon-v0.5.0) faltaba en la lista manual.
        self.assertIn("security-audit", contract.SKILLS)
        for s in contract.SKILLS:
            self.assertFalse(s.startswith("tmp-"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
