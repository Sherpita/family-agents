# -*- coding: utf-8 -*-
"""test_upstream_registry.py — gate del sistema de vigilancia upstream (cont. 40).

Valida offline (sin red): registro upstream_sources.json contra su schema,
consistencia pin<->NOTICE de ui-ux-pro-max, existencia de consumidores, y las
funciones puras del chequeador (clasificacion de commits con watch_paths,
parsing de atom, comparacion de versiones). La comprobacion en vivo contra
GitHub se hace con `python interop/check_upstream.py` (rc 0/1/2).

Ejecutable: python tests/test_upstream_registry.py  (o pytest tests/)
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import unittest

import jsonschema

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INTEROP = os.path.join(ROOT, "interop")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cu = _load("check_upstream", os.path.join(INTEROP, "check_upstream.py"))

with open(os.path.join(INTEROP, "upstream_sources.json"), encoding="utf-8") as f:
    REGISTRY = json.load(f)
with open(os.path.join(INTEROP, "schema.upstream-sources.v1.json"), encoding="utf-8") as f:
    SCHEMA = json.load(f)


def _source(sid):
    for s in REGISTRY["sources"]:
        if s["id"] == sid:
            return s
    raise AssertionError("fuente %r no registrada" % sid)


class TestRegistry(unittest.TestCase):
    def test_schema_valid(self):
        jsonschema.validate(REGISTRY, SCHEMA)

    def test_consumers_exist(self):
        for s in REGISTRY["sources"]:
            consumer = s["consumer"]
            self.assertTrue(consumer.startswith("skills/"),
                            "%s: consumer %r debe ser skills/<nombre>" % (s["id"], consumer))
            self.assertTrue(os.path.isdir(os.path.join(ROOT, consumer.replace("/", os.sep))),
                            "%s: consumidor %r no existe en el canon" % (s["id"], consumer))

    def test_uiux_pin_matches_notice(self):
        """El pin del registro == version de la linea **Origen:** de NOTICE.md
        (misma verdad que usa el chequeador skill-local; sin estado duplicado)."""
        notice = os.path.join(ROOT, "skills", "ui-ux-pro-max", "NOTICE.md")
        with open(notice, encoding="utf-8") as f:
            text = f.read()
        m = re.search(r"\*\*Origen:\*\*[^\n]*?versi[oó]n\s+v?(\d+\.\d+\.\d+)", text)
        self.assertIsNotNone(m, "NOTICE.md sin linea **Origen:** con version")
        self.assertEqual("v" + m.group(1), _source("ui-ux-pro-max")["pin"])

    def test_security_audit_sources_registered(self):
        """Las dos fuentes de skills/security-audit (peticion usuario cont. 40)
        existen con feed=commits, pin SHA hex, y superficie vigilada."""
        sa = [s for s in REGISTRY["sources"] if s["consumer"] == "skills/security-audit"]
        self.assertEqual({"cloudflare-security-audit-skill", "google-mantis"},
                         {s["id"] for s in sa})
        for s in sa:
            self.assertEqual("commits", s["feed"])
            self.assertEqual("distilled", s["mode"])
            self.assertRegex(s["pin"], r"^[0-9a-f]{7,40}$")
            self.assertIn("pinned_at", s)
            self.assertTrue(s.get("watch_paths"), "%s: feed commits exige watch_paths" % s["id"])

    def test_modes_and_feeds_are_known(self):
        for s in REGISTRY["sources"]:
            self.assertIn(s["mode"], {"verbatim", "distilled", "reference-only"})
            self.assertIn(s["feed"], {"releases", "commits"})
            self.assertIn(s["license"], {"MIT", "Apache-2.0"})  # fuentes reales hoy


class TestClassifyCommits(unittest.TestCase):
    def test_aligned(self):
        state, detail = cu.classify_commits({"ahead_by": 0, "files": []}, ["skills/"])
        self.assertEqual("aligned", state)

    def test_drift_on_watch_path(self):
        payload = {"ahead_by": 3, "files": [
            {"filename": "skills/mantis-review/SKILL.md"},
            {"filename": "src/config.py"},
        ]}
        state, detail = cu.classify_commits(payload, ["skills/", "README.md"])
        self.assertEqual("drift", state)
        self.assertIn("skills/mantis-review/SKILL.md", detail)

    def test_noise_outside_watch_path(self):
        payload = {"ahead_by": 27, "files": [
            {"filename": "src/graph_loader.py"},
            {"filename": "docs/models/qwen.md"},
        ]}
        state, detail = cu.classify_commits(payload, ["skills/", "README.md"])
        self.assertEqual("noise", state)
        self.assertIn("27", detail)

    def test_no_watch_paths_any_commit_is_drift(self):
        payload = {"ahead_by": 1, "files": [{"filename": "bench/cases/x.json"}]}
        state, _ = cu.classify_commits(payload, [])
        self.assertEqual("drift", state)

    def test_watch_hit_exact_and_dir(self):
        self.assertTrue(cu.watch_hit("README.md", ["README.md"]))
        self.assertFalse(cu.watch_hit("READMEX.md", ["README.md"]))
        self.assertTrue(cu.watch_hit("skills/a/b.md", ["skills/"]))
        self.assertFalse(cu.watch_hit("src/a/b.md", ["skills/"]))


class TestReleasesHelpers(unittest.TestCase):
    ATOM_FIXTURE = (
        b'<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom">'
        b'<entry><updated>2026-05-01T00:00:00Z</updated><title>v1.0.0</title></entry>'
        b'<entry><updated>2026-08-13T00:00:00Z</updated><title>v2.15.0</title></entry>'
        b'<entry><updated>2026-06-01T00:00:00Z</updated><title>v1.5.0</title></entry>'
        b'</feed>'
    )

    def test_latest_release_tag_by_updated(self):
        self.assertEqual("v2.15.0", cu.latest_release_tag(self.ATOM_FIXTURE))

    def test_version_tuple_and_compare(self):
        self.assertEqual((2, 15, 0), cu.version_tuple("v2.15.0"))
        self.assertEqual("aligned", cu.compare_versions("v2.15.0", "v2.15.0"))
        self.assertEqual("newer", cu.compare_versions("v2.16.0", "v2.15.0"))
        self.assertEqual("older", cu.compare_versions("v2.14.9", "v2.15.0"))

    def test_check_source_unknown_feed_is_no_determinable(self):
        src = {"id": "x", "repo": "a/b", "feed": "caracoles", "pin": "v1.0.0"}
        rc, line = cu.check_source(src)
        self.assertEqual(2, rc)
        self.assertIn("NO DETERMINABLE", line)


if __name__ == "__main__":
    unittest.main(verbosity=2)
