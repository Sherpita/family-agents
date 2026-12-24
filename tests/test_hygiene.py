"""Tests de hygiene.py v2 (kit interop) — P1 2026-12-18.

Fixture temporal aislada (tempfile); no tocan proyectos reales.
Ejecutable: python tests/test_hygiene.py  (o pytest tests/)
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location("hygiene", os.path.join(ROOT, "interop", "hygiene.py"))
hygiene = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hygiene)


def touch(path, age_days, content="x" * 16):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    ts = time.time() - age_days * 86400
    os.utime(path, (ts, ts))


class HygieneBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="hyg_test_")
        self.proj = os.path.join(self.tmp, "proj")
        os.makedirs(self.proj)
        self.cfg = hygiene.load_config(self.proj)  # solo defaults

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_cmd(self, fn, *a):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = fn(*a)
        return rc, buf.getvalue()


class TestScratchSweep(HygieneBase):
    def test_sweep_mueve_antiguos_y_conserva_recientes(self):
        touch(os.path.join(self.proj, "_old.txt"), 10)
        touch(os.path.join(self.proj, "_new.txt"), 1)
        rc, out = self.run_cmd(hygiene.sweep, self.proj, self.cfg, True, 7)
        self.assertIn("SWEEP moved=1", out)
        self.assertFalse(os.path.exists(os.path.join(self.proj, "_old.txt")))
        self.assertTrue(os.path.exists(os.path.join(self.proj, "_new.txt")))
        q = os.path.join(self.proj, "skill_state", "quarantine")
        batches = os.listdir(q)
        self.assertEqual(len(batches), 1)
        man = json.load(open(os.path.join(q, batches[0], "manifest.json"), encoding="utf-8"))
        self.assertEqual(man["entries"][0]["src"], "_old.txt")

    def test_dry_run_no_mueve(self):
        touch(os.path.join(self.proj, "_old.txt"), 10)
        rc, out = self.run_cmd(hygiene.sweep, self.proj, self.cfg, False, 7)
        self.assertIn("DRY-RUN matched=1", out)
        self.assertTrue(os.path.exists(os.path.join(self.proj, "_old.txt")))


class TestArtifactDirs(HygieneBase):
    def setUp(self):
        super().setUp()
        self.cfg["artifact_dirs"] = [
            {"pattern": "tmp", "max_age_days": 7},
            {"pattern": "unsloth-tmp", "max_age_days": 3},
        ]

    def test_edad_propia_por_patron(self):
        touch(os.path.join(self.proj, "tmp", "old10.txt"), 10)    # > 7 -> fuera
        touch(os.path.join(self.proj, "tmp", "new1.txt"), 1)      # <= 7 -> dentro
        touch(os.path.join(self.proj, "unsloth-tmp", "old5.bin"), 5)  # > 3 -> fuera
        touch(os.path.join(self.proj, "unsloth-tmp", "new1.bin"), 1)
        rc, out = self.run_cmd(hygiene.sweep, self.proj, self.cfg, True, 7)
        self.assertIn("SWEEP moved=2", out)
        self.assertFalse(os.path.exists(os.path.join(self.proj, "tmp", "old10.txt")))
        self.assertTrue(os.path.exists(os.path.join(self.proj, "tmp", "new1.txt")))
        self.assertFalse(os.path.exists(os.path.join(self.proj, "unsloth-tmp", "old5.bin")))
        self.assertTrue(os.path.exists(os.path.join(self.proj, "unsloth-tmp", "new1.bin")))
        # los directorios-artefacto se conservan
        self.assertTrue(os.path.isdir(os.path.join(self.proj, "tmp")))
        self.assertTrue(os.path.isdir(os.path.join(self.proj, "unsloth-tmp")))

    def test_proteccion_manda_sobre_artefacto(self):
        self.cfg["artifact_dirs"].append({"pattern": "skill_state", "max_age_days": 1})
        touch(os.path.join(self.proj, "skill_state", "keepme.txt"), 30)
        rc, out = self.run_cmd(hygiene.sweep, self.proj, self.cfg, True, 7)
        self.assertIn("moved=0", out)
        self.assertTrue(os.path.exists(os.path.join(self.proj, "skill_state", "keepme.txt")))

    def test_patron_con_separadores(self):
        self.cfg["artifact_dirs"] = [{"pattern": "*/tmp/agent-reports", "max_age_days": 7}]
        touch(os.path.join(self.proj, "pkg", "tmp", "agent-reports", "r1.txt"), 10)
        touch(os.path.join(self.proj, "pkg", "tmp", "agent-reports", "r2.txt"), 2)
        touch(os.path.join(self.proj, "pkg", "src", "keep.py"), 400)  # fuera del patrón
        rc, out = self.run_cmd(hygiene.sweep, self.proj, self.cfg, True, 7)
        self.assertIn("SWEEP moved=1", out)
        self.assertFalse(os.path.exists(os.path.join(self.proj, "pkg", "tmp", "agent-reports", "r1.txt")))
        self.assertTrue(os.path.exists(os.path.join(self.proj, "pkg", "tmp", "agent-reports", "r2.txt")))


class TestPurgeAndAuto(HygieneBase):
    def _make_batch(self, name, created_iso, n_entries=1):
        b = os.path.join(self.proj, "skill_state", "quarantine", name)
        os.makedirs(b)
        touch(os.path.join(b, "f.txt"), 0)
        json.dump({"batch_id": name, "created": created_iso,
                   "entries": [{"src": "f.txt", "rule": "file:f.txt"}]},
                  open(os.path.join(b, "manifest.json"), "w", encoding="utf-8"))

    def test_purge_solo_vencidos(self):
        old_iso = "2026-01-01T00:00:00+00:00"   # > retención (30 d)
        new_iso = time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())
        self._make_batch("20260101-000000", old_iso)
        self._make_batch("29990101-000000", new_iso)
        rc, out = self.run_cmd(hygiene.purge, self.proj, self.cfg)
        self.assertIn("PURGE removed=1", out)
        q = os.path.join(self.proj, "skill_state", "quarantine")
        self.assertFalse(os.path.exists(os.path.join(q, "20260101-000000")))
        self.assertTrue(os.path.exists(os.path.join(q, "29990101-000000")))

    def test_auto_sweep_y_purge(self):
        touch(os.path.join(self.proj, "_old.txt"), 10)
        self._make_batch("20260101-000000", "2026-01-01T00:00:00+00:00")
        self._make_batch("29990101-000000", time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime()))
        rc, out = self.run_cmd(hygiene.auto, self.proj, self.cfg, 7)
        self.assertIn("AUTO sweep_moved=1 purge_removed=1", out)
        self.assertFalse(os.path.exists(os.path.join(self.proj, "_old.txt")))

    def test_purge_auto_off(self):
        self.cfg["purge_auto"] = False
        self._make_batch("20260101-000000", "2026-01-01T00:00:00+00:00")
        rc, out = self.run_cmd(hygiene.auto, self.proj, self.cfg, 7)
        self.assertIn("purge_removed=0", out)
        q = os.path.join(self.proj, "skill_state", "quarantine")
        self.assertTrue(os.path.exists(os.path.join(q, "20260101-000000")))


class TestReportAndConfig(HygieneBase):
    def test_report_detecta_presupuesto(self):
        touch(os.path.join(self.proj, "STATUS_LOG.md"), 0, content="x" * 300 * 1024)
        rc, out = self.run_cmd(hygiene.report, self.proj, self.cfg)
        self.assertIn("sobre presupuesto de lectura", out)
        self.assertIn("STATUS_LOG.md", out)

    def test_config_add_union(self):
        json.dump({"allowed_roots_add": ["mi_dir"], "scratch_patterns_add": ["zzz_*"]},
                  open(os.path.join(self.proj, "hygiene.json"), "w", encoding="utf-8"))
        cfg = hygiene.load_config(self.proj)
        self.assertIn("mi_dir", cfg["allowed_roots"])
        self.assertIn("README.md", cfg["allowed_roots"])       # defaults conservados
        self.assertIn("zzz_*", cfg["scratch_patterns"])
        self.assertIn("_*.txt", cfg["scratch_patterns"])

    def test_restore_list(self):
        b = os.path.join(self.proj, "skill_state", "quarantine", "20260101-000000")
        os.makedirs(b)
        json.dump({"batch_id": "20260101-000000", "created": "2026-01-01T00:00:00+00:00",
                   "entries": [{"src": "a", "rule": "file:a", "restored": True}]},
                  open(os.path.join(b, "manifest.json"), "w", encoding="utf-8"))
        rc, out = self.run_cmd(hygiene.list_batches, self.proj)
        self.assertIn("LIST batches=1", out)
        self.assertIn("restaurados=1", out)


if __name__ == "__main__":
    sys.exit(unittest.main(verbosity=2))
