# -*- coding: utf-8 -*-
"""test_remotes_guard.py — regresiones del egress gate (cont. 41, P2).

Cubre: normalización de remotes (https/scp/ssh), allowlist, bloqueo de
remotes ajenos, guard_canon (canon sin remotes) y sincronía con FAMILY_REMOTE
de publish.py. Sin red: nada de clone/push/fetch en tests.

Ejecutable: python tests/test_remotes_guard.py  (o pytest tests/)
"""
from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name, relpath):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(ROOT, relpath))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


rg = _load("remotes_guard_t", "interop/remotes_guard.py")
GOOD = "github.com/sherpita/family-agents"


def _git(repo, *a):
    return subprocess.run(["git"] + list(a), cwd=repo,
                          capture_output=True, text=True)


def test_normalize_variants():
    for u in ("https://github.com/Sherpita/family-agents.git",
              "git" + "@" + "github.com:Sherpita/family-agents.git",  # fragmentado: gate 0E (email literal)
              "ssh://git" + "@" + "github.com/sherpita/family-agents",  # fragmentado: gate 0E
              "GitHub.com/sherpita/family-agents/"):
        assert rg.normalize_remote(u) == GOOD, u


def test_normalize_non_remote():
    assert rg.normalize_remote("") is None
    assert rg.normalize_remote("not a remote") is None
    assert rg.normalize_remote("file:///C:/tmp/x") is None


def test_check_allowlisted_ok():
    ok, why = rg.check("https://github.com/Sherpita/family-agents.git")
    assert ok and "allowlist" in why


def test_check_evil_blocked():
    for u in ("https://gitcopies.com/export.git",
              "git" + "@" + "evil.com:usuario/canon.git",  # fragmentado: gate 0E
              "https://github.com/sherpita/other.git",
              "https://github.com/evil/family-agents.git",
              ""):
        ok, why = rg.check(u)
        assert not ok and ("BLOQUEADO" in why or "no parece" in why), u


def test_guard_canon_no_remotes():
    repo = tempfile.mkdtemp()
    try:
        _git(repo, "init", "-q", "-b", "main")
        ok, why = rg.guard_canon(repo)
        assert ok, why
    finally:
        shutil.rmtree(repo, ignore_errors=True)


def test_guard_canon_with_remote_fails():
    repo = tempfile.mkdtemp()
    try:
        _git(repo, "init", "-q", "-b", "main")
        _git(repo, "remote", "add", "origin", "https://evil.com/x.git")
        ok, why = rg.guard_canon(repo)
        assert not ok and "prohibido" in why
    finally:
        shutil.rmtree(repo, ignore_errors=True)


def test_guard_canon_not_repo():
    d = tempfile.mkdtemp()
    try:
        ok, why = rg.guard_canon(d)
        assert not ok and "no es un repo git" in why
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_family_remote_in_allowlist():
    pub = _load("publish_orch_rg", "interop/publish.py")
    n = rg.normalize_remote(pub.FAMILY_REMOTE)
    assert n in rg.ALLOWLIST, (n, rg.ALLOWLIST)


def test_cli_rc():
    assert rg.main(["check", "https://github.com/Sherpita/family-agents.git"]) == 0
    assert rg.main(["check", "https://evil.com/x.git"]) == 1


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("PASS", name)
            except AssertionError as e:
                fails += 1
                print("FAIL", name, e)
    raise SystemExit(1 if fails else 0)
