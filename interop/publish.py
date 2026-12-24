#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""publish.py — orquestador de publicacion en verde (S23.2, un comando).

Subcomandos:
  publish : gates -> export -> audit 0E -> mirror remoto -> commit snapshot
            (noreply) -> tag -> push -> verificacion ls-remote.
            Gate rojo => aborta (rc 2), no publica nada.
  status  : mide el desfase entre export local y punta remota (no publica).
  restore : recuperacion ante desastre — clona remoto -> audit 0E -> despliega
            con --apply (por defecto dry-run; P3: apply solo con aprobacion
            explicita del usuario). El remoto nunca es fuente de edicion.

Invariantes de seguridad (CONTRACT S22/S23): jamas se pushea el historial
local (B5/B6), jamas el arbol local en bruto (solo export saneado), audit
0E duro, identidad noreply, sin force-push (B7). Aplica a FAMILY y a todos
los proyectos consumidores.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_INTEROP = os.path.join(ROOT, "interop")
if _INTEROP not in sys.path:
    sys.path.insert(0, _INTEROP)
import publish_audit as pa  # noqa: E402
import remotes_guard as rg  # noqa: E402

FAMILY_REMOTE = "https://github.com/Sherpita/family-agents.git"
NOREPLY_NAME = "Sherpita"
NOREPLY_EMAIL = "Sherpita@users.noreply.github.com"


def _run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def _hash_file(p):
    # Normaliza CRLF->LF antes de hashear: core.autocrlf=true (Windows) convierte
    # los checks out a CRLF y contaminaria la medicion de desfase; git ya normaliza
    # el texto a LF al commitear, asi que CRLF y LF son el MISMO contenido publicado.
    with open(p, "rb") as fh:
        data = fh.read()
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def _tree_files(root):
    out = {}
    for dp, dns, fns in os.walk(root):
        if ".git" in dns:
            dns.remove(".git")
        for fn in fns:
            p = os.path.join(dp, fn)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            out[rel] = _hash_file(p)
    return out


def sync_tree(src, dst):
    """Espeja ficheros de src en dst (excluye .git). Devuelve (alt, mod, bor)."""
    s, d = _tree_files(src), _tree_files(dst)
    added = [r for r in s if r not in d]
    changed = [r for r in s if r in d and s[r] != d[r]]
    deleted = [r for r in d if r not in s]
    for r in added + changed:
        sp = os.path.join(src, *r.split("/"))
        dp = os.path.join(dst, *r.split("/"))
        os.makedirs(os.path.dirname(dp) or dst, exist_ok=True)
        shutil.copy2(sp, dp)
    for r in deleted:
        try:
            os.remove(os.path.join(dst, *r.split("/")))
        except OSError:
            pass
    return len(added), len(changed), len(deleted)


def gates(canon):
    """Paso 1 de S23.2: gates completos. Devuelve (ok, [(nombre, ok, detalle)])."""
    lines = []
    ok = True
    rc, out = _run(["git", "status", "--porcelain"], cwd=canon)
    clean = rc == 0 and not out.strip()
    lines.append(("tree-clean", clean,
                  "limpio" if clean else "CAMBIOS SIN COMMITEAR"))
    ok = ok and clean
    rc, out = _run([sys.executable, "-m", "pytest", "tests", "-q"], cwd=canon)
    last = out.strip().splitlines()[-1] if out.strip() else "rc=%d" % rc
    lines.append(("pytest", rc == 0, last))
    ok = ok and (rc == 0)
    rc, out = _run([sys.executable, os.path.join("interop", "skill_audit.py")],
                   cwd=canon)
    good = "0 hallazgos" in out
    det = [l for l in out.splitlines() if "total" in l]
    lines.append(("skill_audit", good, det[-1] if det else "rc=%d" % rc))
    ok = ok and good
    rc, out = _run([sys.executable, os.path.join("interop", "hygiene.py"),
                    "report", "."], cwd=canon)
    good = "ERROR" not in out
    lines.append(("hygiene", good, "sin ERROR" if good else "ERROR detectado"))
    ok = ok and good
    ok_r, det_r = rg.guard_canon(canon)
    lines.append(("remotes-guard", ok_r, det_r))
    ok = ok and ok_r
    return ok, lines


def latest_tag(canon):
    rc, out = _run(["git", "tag", "--list", "canon-v*"], cwd=canon)
    if rc != 0:
        return None
    tags = [x.strip() for x in out.splitlines() if x.strip()]

    def key(t):
        try:
            return tuple(int(x) for x in t.split("canon-v", 1)[1].split("."))
        except (ValueError, IndexError):
            return (0,)

    return max(tags, key=key) if tags else None


def next_tag(canon):
    t = latest_tag(canon)
    if not t:
        return "canon-v0.1.0"
    head, _, patch = t.rpartition(".")
    try:
        return "%s.%d" % (head, int(patch) + 1)
    except ValueError:
        return t + ".1"


def clone_or_init(remote, dest):
    """Clona el remoto; si esta vacio/falla, init + remote (primer push)."""
    rc, out = _run(["git", "clone", "--quiet", remote, dest])
    if rc == 0:
        return True
    os.makedirs(dest, exist_ok=True)
    _run(["git", "init", "-q", "-b", "main"], cwd=dest)
    _run(["git", "remote", "add", "origin", remote], cwd=dest)
    return False


def cmd_publish(args):
    canon = os.path.abspath(args.canon)
    ok_r, why_r = rg.check(args.remote)
    if not ok_r:
        print("publish: egress BLOQUEADO — %s" % why_r)
        return 2
    ok, lines = gates(canon)
    for name, good, detail in lines:
        print("gate %-12s %s  %s" % (name, "OK  " if good else "FAIL", detail))
    if not ok:
        print("publish: gate rojo => ABORT (no se ha publicado nada)")
        return 2
    work = tempfile.mkdtemp(prefix="pub_")
    try:
        exp = os.path.join(work, "export")
        if pa.export(canon, exp, force=True) != 0:
            print("publish: export/audit FALLA => ABORT")
            return 2
        clone = os.path.join(work, "clone")
        clone_or_init(args.remote, clone)
        added, changed, deleted = sync_tree(exp, clone)
        if not (added or changed or deleted):
            print("publish: remote al dia — nada que publicar")
            return 0
        tag = args.tag or next_tag(canon)
        _run(["git", "config", "user.name", NOREPLY_NAME], cwd=clone)
        _run(["git", "config", "user.email", NOREPLY_EMAIL], cwd=clone)
        msg = ("%s: publicacion en verde (gates OK; export audit 0E; "
               "+%d ~%d -%d ficheros)" % (tag, added, changed, deleted))
        _run(["git", "add", "-A"], cwd=clone)
        rc, out = _run(["git", "commit", "-q", "-m", msg], cwd=clone)
        if rc != 0:
            print("publish: commit FALLA:", out[-300:])
            return 2
        _run(["git", "tag", tag], cwd=clone)
        rc, out = _run(["git", "push", "-q", "origin", "HEAD:main"], cwd=clone)
        if rc != 0:
            print("publish: push FALLA:", out[-300:])
            return 2
        rc, out = _run(["git", "push", "-q", "origin", tag], cwd=clone)
        if rc != 0:
            print("publish: push de tag FALLA:", out[-300:])
            return 2
        rc, head = _run(["git", "rev-parse", "HEAD"], cwd=clone)
        head = head.strip()
        rc, out = _run(["git", "ls-remote", args.remote,
                        "refs/heads/main", "refs/tags/" + tag])
        if head not in out:
            print("publish: verificacion ls-remote FALLA")
            return 2
        print("publish: OK — %s = tag %s = %s" % (args.remote, tag, head[:12]))
        print("publish: +%d ~%d -%d ficheros | registrar publicacion en "
              "STATUS_REPORT" % (added, changed, deleted))
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


def cmd_status(args):
    canon = os.path.abspath(args.canon)
    ok_r, why_r = rg.check(args.remote)
    if not ok_r:
        print("status: egress BLOQUEADO — %s" % why_r)
        return 2
    work = tempfile.mkdtemp(prefix="pubst_")
    try:
        exp = os.path.join(work, "export")
        if pa.export(canon, exp, force=True) != 0:
            print("status: export/audit local FALLA (corregir antes de medir)")
            return 2
        clone = os.path.join(work, "clone")
        clone_or_init(args.remote, clone)
        s, d = _tree_files(exp), _tree_files(clone)
        added = sorted(r for r in s if r not in d)
        changed = sorted(r for r in s if r in d and s[r] != d[r])
        deleted = sorted(r for r in d if r not in s)
        n = len(added) + len(changed) + len(deleted)
        if n == 0:
            print("status: al dia — export local == punta remota (desfase 0)")
            return 0
        print("status: DESFASE %d ficheros (+%d ~%d -%d)"
              % (n, len(added), len(changed), len(deleted)))
        for r in (added + changed + deleted)[:20]:
            print("   ", r)
        if n > 20:
            print("    ... %d mas" % (n - 20))
        print("status: `publish.py publish` sincroniza (gate verde requerido)")
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


def cmd_restore(args):
    ok_r, why_r = rg.check(args.remote)
    if not ok_r:
        print("restore: egress BLOQUEADO — %s" % why_r)
        return 2
    work = tempfile.mkdtemp(prefix="pubre_")
    try:
        clone = os.path.join(work, "clone")
        clone_or_init(args.remote, clone)
        errors, warns, scanned = pa.audit_dir(clone)
        print("restore: snapshot auditado — %d ficheros, %d ERROR, %d WARN"
              % (scanned, len(errors), len(warns)))
        if errors:
            for e in errors[:10]:
                print("   ERROR:", e)
            print("restore: ABORT — el snapshot no pasa audit (nunca desplegar)")
            return 2
        target = os.path.abspath(args.target)
        if not args.apply:
            print("restore: dry-run — con --apply desplegaria %d ficheros "
                  "saneados en %s" % (scanned, target))
            print("restore: (P3: --apply solo con aprobacion explicita)")
            return 0
        n = 0
        for dp, dns, fns in os.walk(clone):
            if ".git" in dns:
                dns.remove(".git")
            for fn in fns:
                src = os.path.join(dp, fn)
                rel = os.path.relpath(src, clone)
                dst = os.path.join(target, rel)
                os.makedirs(os.path.dirname(dst) or target, exist_ok=True)
                shutil.copy2(src, dst)
                n += 1
        print("restore: %d ficheros saneados desplegados en %s" % (n, target))
        print("restore: siguiente paso — correr gates (pytest/skill_audit) "
              "en el destino antes de confiar en el")
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Orquestador de publicacion en verde (S23.2)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("publish", help="gates->export->audit->mirror->push")
    p.add_argument("--canon", default=".")
    p.add_argument("--remote", default=FAMILY_REMOTE)
    p.add_argument("--tag", default=None,
                   help="tag canon-vX.Y.Z (defecto: bump patch automatico)")
    p.set_defaults(fn=cmd_publish)
    s = sub.add_parser("status", help="desfase local vs remoto (no publica)")
    s.add_argument("--canon", default=".")
    s.add_argument("--remote", default=FAMILY_REMOTE)
    s.set_defaults(fn=cmd_status)
    r = sub.add_parser("restore",
                       help="recuperacion ante desastre desde el remoto")
    r.add_argument("--remote", default=FAMILY_REMOTE)
    r.add_argument("--target", required=True)
    r.add_argument("--apply", action="store_true")
    r.set_defaults(fn=cmd_restore)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
