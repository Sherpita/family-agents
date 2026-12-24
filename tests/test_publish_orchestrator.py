# -*- coding: utf-8 -*-
"""test_publish_orchestrator.py — regresiones del orquestador publish.py (S23.2).

Cubre: bump de tag canon, espejo de arbol sync_tree (alta/mod/baja, .git
intocado), lista blanca BINARY_ALLOW en export, y gates (tree-clean bloquea).
Sin red: nada de clone/push en tests.

Ejecutable: python tests/test_publish_orchestrator.py  (o pytest tests/)
"""
from __future__ import annotations

import importlib.util
import os
import shutil
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name, relpath):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(ROOT, relpath))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pub = _load("publish_orch", "interop/publish.py")
pa = _load("publish_audit_t2", "interop/publish_audit.py")


def _git(repo, *args):
    return pub._run(["git"] + list(args), cwd=repo)


def test_tag_bump():
    repo = tempfile.mkdtemp()
    try:
        _git(repo, "init", "-q", "-b", "main")
        _git(repo, "config", "user.email", "t@t")
        _git(repo, "config", "user.name", "t")
        _git(repo, "commit", "-q", "--allow-empty", "-m", "x")
        _git(repo, "tag", "canon-v0.17.0")
        _git(repo, "tag", "canon-v0.16.2")
        assert pub.latest_tag(repo) == "canon-v0.17.0"
        assert pub.next_tag(repo) == "canon-v0.17.1"
        # sin tags -> semilla
        empty = tempfile.mkdtemp()
        try:
            assert pub.next_tag(empty) == "canon-v0.1.0"
        finally:
            shutil.rmtree(empty, ignore_errors=True)
    finally:
        shutil.rmtree(repo, ignore_errors=True)


def test_sync_tree_add_change_delete():
    src, dst = tempfile.mkdtemp(), tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(src, "a"))
        with open(os.path.join(src, "new.md"), "w") as fh:
            fh.write("n")
        with open(os.path.join(src, "a", "ch.md"), "w") as fh:
            fh.write("v2")
        os.makedirs(os.path.join(dst, "a"))
        with open(os.path.join(dst, "old.md"), "w") as fh:
            fh.write("o")
        with open(os.path.join(dst, "a", "ch.md"), "w") as fh:
            fh.write("v1")
        os.makedirs(os.path.join(dst, ".git"))
        with open(os.path.join(dst, ".git", "keep"), "w") as fh:
            fh.write("g")
        a, c, d = pub.sync_tree(src, dst)
        assert (a, c, d) == (1, 1, 1), (a, c, d)
        assert os.path.isfile(os.path.join(dst, "new.md"))
        assert not os.path.exists(os.path.join(dst, "old.md"))
        assert os.path.isfile(os.path.join(dst, ".git", "keep"))  # .git intacto
    finally:
        shutil.rmtree(src, ignore_errors=True)
        shutil.rmtree(dst, ignore_errors=True)


def test_binary_allow_whitelist():
    canon, dest = tempfile.mkdtemp(), tempfile.mkdtemp()
    try:
        _git(canon, "init", "-q", "-b", "main")
        _git(canon, "config", "user.email", "t@t")
        _git(canon, "config", "user.name", "t")
        with open(os.path.join(canon, "icon.png"), "wb") as fh:
            fh.write(b"\x89PNG")
        _git(canon, "add", "-A")
        _git(canon, "commit", "-q", "-m", "x")
        assert pa._is_binary("icon.png")
        pa.BINARY_ALLOW.add("icon.png")
        try:
            assert not pa._is_binary("icon.png")
            assert pa.export(canon, dest, force=True) == 0
            assert os.path.isfile(os.path.join(dest, "icon.png"))
        finally:
            pa.BINARY_ALLOW.discard("icon.png")
    finally:
        shutil.rmtree(canon, ignore_errors=True)
        shutil.rmtree(dest, ignore_errors=True)


def test_gates_tree_clean_blocks():
    repo = tempfile.mkdtemp()
    try:
        _git(repo, "init", "-q")
        with open(os.path.join(repo, "uncommitted.txt"), "w") as fh:
            fh.write("x")
        ok, lines = pub.gates(repo)
        names = {n: g for n, g, _ in lines}
        assert names["tree-clean"] is False
        assert ok is False
    finally:
        shutil.rmtree(repo, ignore_errors=True)


# ---- cont. 41 (P2): egress guard en publish.py ----

def _ns(**kw):
    import argparse
    base = dict(canon=ROOT, remote="", tag=None,
                target=tempfile.mkdtemp(), apply=False)
    base.update(kw)
    return argparse.Namespace(**base)


def test_egress_guard_blocks_before_gates():
    import contextlib
    import io as _io
    for fn in (pub.cmd_publish, pub.cmd_status, pub.cmd_restore):
        buf = _io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = fn(_ns(remote="https://gitcopies.com/x.git"))
        assert rc == 2, fn.__name__
        assert "BLOQUEADO" in buf.getvalue(), (fn.__name__, buf.getvalue())


def test_publish_py_uses_remotes_guard():
    src = open(os.path.join(ROOT, "interop", "publish.py"),
               encoding="utf-8").read()
    assert "rg.check(args.remote)" in src
    assert "rg.guard_canon(canon)" in src
    assert "import remotes_guard as rg" in src
