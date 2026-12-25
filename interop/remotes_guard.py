#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""remotes_guard.py — egress gate: allowlist de remotes git (cont. 41, P2).

Por qué (antipatrón «gitcopies» de divulgación pública 2026-12): el ataque más
peligroso para FAMILY es SALIENTE — una instrucción inyectada que convenza a
un agente de añadir un remote ajeno y pushear exfiltra el canon (código,
historial, secretos). Este gate convierte la norma §23 (canon sin remote;
publicación solo al espejo) en chequeo determinista offline:

  check <url>   ¿puede tocarse este remote? (normaliza y compara allowlist)
  canon <dir>   ¿el canon tiene remotes git? (debe tener CERO)

Códigos de salida: 0 = permitido · 1 = bloqueado · 2 = error de uso.
ALLOWLIST es la fuente única de verdad de egress: injection_scan.py la importa
para filtrar falsos positivos del patrón de exfiltración, y los tests
verifican que FAMILY_REMOTE de publish.py pertenece a ella. Cambios aquí
requieren registro en CHANGELOG (habilitación no silenciosa, patrón §23.2.4).
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys

# Fuente única de verdad de egress (S23). Normalizado a host/path en minúsculas.
ALLOWLIST = {"github.com/sherpita/family-agents"}


def normalize_remote(url):
    """Normaliza un remote a 'host/path' (minúsculas, sin esquema, sin .git).
    Devuelve None si no parece un remote git normalizable (fail-closed)."""
    if not url or not isinstance(url, str):
        return None
    u = url.strip().strip("\"'")
    u = re.sub(r"(?i)^(?:ssh|https?|git)://", "", u)
    u = re.sub(r"^[\w.\-]+@", "", u)  # prefijo de usuario (git@)
    if ":" in u and "/" not in u.split(":")[0]:  # scp-style host:path
        host, _, path = u.partition(":")
        u = host + "/" + path
    u = u.strip().rstrip("/")
    if u.lower().endswith(".git"):
        u = u[:-4]
    if "/" not in u:
        return None
    host, _, path = u.partition("/")
    host, path = host.lower(), path.strip("/").lower()
    if not host or "." not in host or not path:
        return None
    return host + "/" + path


def check(url):
    """(ok, detalle). ok=True solo si el remote normalizado está en ALLOWLIST."""
    n = normalize_remote(url)
    if n is None:
        return False, "no parece un remote git normalizable: %r" % (url,)
    if n in ALLOWLIST:
        return True, "allowlist: %s" % n
    return False, "BLOQUEADO: %s fuera de la allowlist de egress %s" % (
        n, sorted(ALLOWLIST))


def canon_remotes(canon_dir):
    """Remotes del repo git en canon_dir; None si no es un repo git."""
    try:
        r = subprocess.run(["git", "remote"], cwd=canon_dir,
                           capture_output=True, text=True, timeout=30)
    except Exception:
        return None
    if r.returncode != 0:
        return None
    return [x.strip() for x in (r.stdout or "").splitlines() if x.strip()]


def guard_canon(canon_dir):
    """(ok, detalle): el canon NO debe tener remotes git (S23; canon solo-local)."""
    rems = canon_remotes(canon_dir)
    if rems is None:
        return False, "no es un repo git: %s" % canon_dir
    if rems:
        return False, "canon con remotes git (prohibido, S23): %s" % rems
    return True, "canon sin remotes git"


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser(
        description="Egress gate: allowlist de remotes git (S23)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="¿permitido tocar este remote?")
    c.add_argument("url")
    k = sub.add_parser("canon", help="¿canon sin remotes git?")
    k.add_argument("dir")
    args = ap.parse_args(argv)
    if args.cmd == "check":
        ok, why = check(args.url)
        print(("remotes-guard: OK — " if ok else "remotes-guard: FAIL — ") + why)
        return 0 if ok else 1
    ok, why = guard_canon(args.dir)
    print(("remotes-guard: OK — " if ok else "remotes-guard: FAIL — ") + why)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
