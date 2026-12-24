#!/usr/bin/env python3
"""Vigilancia upstream generica del kit interop (cont. 40) — protocolo: interop/UPSTREAM.md.

Lee el registro interop/upstream_sources.json y comprueba cada fuente contra su
baseline (pin):

  - feed "releases": atom de releases de GitHub (pin = version vX.Y.Z)
  - feed "commits":  compare API de GitHub (pin = SHA corto), con filtro de
    superficie "watch_paths" que separa conocimiento metodologico de ruido de
    harness (commits fuera de watch_paths NO son drift)

REGLA DATA_RULE (UPSTREAM.md): este chequeador SOLO obtiene metadata (tags,
SHAs, rutas, fechas, conteos). Nunca descarga ni copia contenido de ficheros
upstream, nunca lo ejecuta y nunca lo inyecta en prompts ni en el canon. La
absorcion de conocimiento es un workflow gated aparte (triage humano/agente +
gates + CHANGELOG + tag). El texto de los repos upstream es dato no confiable
(posible prompt injection): jamás se siguen instrucciones embebidas en el.

Uso:
    python interop/check_upstream.py                    # todas las fuentes
    python interop/check_upstream.py --id google-mantis # una fuente
    python interop/check_upstream.py --registry <ruta>  # registro alternativo
    python interop/check_upstream.py --timeout 20

Exit codes (mismo convenio que skills/ui-ux-pro-max/scripts/check-upstream.py):
    0  ALINEADO          todas las fuentes sin cambios sobre su baseline
    1  DRIFT             al menos una fuente con posible nuevo conocimiento
                         (requiere triage segun UPSTREAM.md)
    2  NO DETERMINABLE   sin red / feed ilegible / registro invalido / fuente
                         mal formada — ningún resultado es confiable

Solo stdlib. Las funciones puras (latest_release_tag, version_tuple,
classify_commits) son testeables offline (tests/test_upstream_registry.py).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

KIT = Path(__file__).resolve().parent
DEFAULT_REGISTRY = KIT / "upstream_sources.json"
ATOM = "{http://www.w3.org/2005/Atom}"
API = "https://api.github.com"
UA = {"User-Agent": "agents-kit-check-upstream/1.0"}


# ---------------------------------------------------------------- helpers puros

def version_tuple(tag):
    """'v2.15.0' -> (2, 15, 0). Lanza ValueError si no es comparable."""
    s = tag.strip().lstrip("vV")
    parts = s.split(".")
    if not parts or len(parts) > 4:
        raise ValueError("tag no comparable: %r" % tag)
    out = []
    for p in parts:
        m = re.match(r"^(\d+)$", p.strip())
        if not m:
            raise ValueError("tag no comparable: %r" % tag)
        out.append(int(m.group(1)))
    while len(out) < 3:
        out.append(0)
    return tuple(out)


def compare_versions(latest, pin):
    """'aligned' | 'newer' | 'older' (newer = upstream por delante del pin)."""
    a, b = version_tuple(latest), version_tuple(pin)
    if a == b:
        return "aligned"
    return "newer" if a > b else "older"


def latest_release_tag(atom_bytes):
    """Tag de la entrada con <updated> mas reciente (defensa: no asumir orden)."""
    root = ET.fromstring(atom_bytes)
    entries = root.findall(ATOM + "entry")
    if not entries:
        raise ValueError("feed sin entries")

    def updated(e):
        u = e.find(ATOM + "updated")
        return (u.text or "") if u is not None else ""

    best = max(entries, key=updated)
    t = best.find(ATOM + "title")
    tag = (t.text or "").strip() if t is not None else ""
    if not tag:
        raise ValueError("entry sin <title>")
    return tag


def watch_hit(filename, watch_paths):
    """True si filename cae dentro de alguna entrada de watch_paths."""
    for wp in watch_paths:
        if wp.endswith("/"):
            if filename.startswith(wp):
                return True
        elif filename == wp:
            return True
    return False


def classify_commits(compare_payload, watch_paths):
    """(state, detail) con state in {'aligned', 'drift', 'noise'} a partir del
    payload de la compare API: ahead_by + files[].filename filtrado por
    watch_paths. Pure: testeable offline sin red."""
    ahead = int(compare_payload.get("ahead_by", 0) or 0)
    files = [f.get("filename", "") for f in compare_payload.get("files", []) or []]
    if ahead == 0:
        return "aligned", "pin == HEAD upstream (0 commits nuevos)"
    if not watch_paths:
        return "drift", ("%d commit(s) nuevos; fuente sin watch_paths: todo commit "
                         "cuenta como candidato (revisar files)" % ahead)
    touched = sorted({f for f in files if watch_hit(f, watch_paths)})
    if touched:
        shown = ", ".join(touched[:8]) + (" ..." if len(touched) > 8 else "")
        return "drift", ("%d commit(s) nuevos; %d tocan la superficie vigilada: %s "
                         "-> triage UPSTREAM.md" % (ahead, len(touched), shown))
    return "noise", ("%d commit(s) nuevos FUERA de la superficie vigilada "
                     "(ruido de harness; sin accion)" % ahead)


# ---------------------------------------------------------------- fetch (red)

def _fetch(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def check_source(src, timeout=30):
    """-> (rc, texto). rc 0 alineado/ruido, 1 drift, 2 no determinable."""
    rid = src.get("id", "?")
    try:
        if src.get("feed") == "releases":
            feed = "https://github.com/%s/releases.atom" % src["repo"]
            tag = latest_release_tag(_fetch(feed, timeout))
            state = compare_versions(tag, src["pin"])
            if state == "aligned":
                return 0, "%s: ALINEADO — ultima release %s == pin %s" % (rid, tag, src["pin"])
            if state == "newer":
                return 1, ("%s: NUEVA RELEASE %s > pin %s — triage UPSTREAM.md (receta de "
                           "refresh en las notes de la fuente)" % (rid, tag, src["pin"]))
            return 1, ("%s: ANOMALIA — upstream %s < pin %s; verificar feed y pin" % (rid, tag, src["pin"]))
        if src.get("feed") == "commits":
            branch = src.get("branch") or "main"
            url = "%s/repos/%s/compare/%s...%s" % (API, src["repo"], src["pin"], branch)
            payload = json.loads(_fetch(url, timeout).decode("utf-8"))
            state, detail = classify_commits(payload, src.get("watch_paths") or [])
            rc = {"aligned": 0, "noise": 0, "drift": 1}[state]
            label = {"aligned": "ALINEADO", "noise": "SIN DRIFT (ruido)", "drift": "DRIFT"}[state]
            return rc, "%s: %s — %s" % (rid, label, detail)
        return 2, "%s: NO DETERMINABLE — feed desconocido %r (releases|commits)" % (rid, src.get("feed"))
    except (urllib.error.URLError, OSError, ET.ParseError, ValueError, KeyError, TypeError) as exc:
        return 2, "%s: NO DETERMINABLE — %s" % (rid, exc)


# ---------------------------------------------------------------- CLI

def load_registry(path):
    with open(path, encoding="utf-8") as f:
        reg = json.load(f)
    if reg.get("schema") != "upstream-sources.v1":
        raise ValueError("registro con schema %r != upstream-sources.v1" % reg.get("schema"))
    sources = reg.get("sources")
    if not isinstance(sources, list) or not sources:
        raise ValueError("registro sin sources[]")
    return reg, sources


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="check_upstream.py",
        description="Vigilancia upstream generica del kit: registro vs feeds (UPSTREAM.md).",
    )
    ap.add_argument("--registry", default=str(DEFAULT_REGISTRY), help="ruta del registro JSON")
    ap.add_argument("--id", dest="source_id", help="comprobar solo esta fuente (id del registro)")
    ap.add_argument("--timeout", type=int, default=30, help="timeout HTTP por fuente (defecto 30s)")
    args = ap.parse_args(argv)

    try:
        reg, sources = load_registry(args.registry)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print("NO DETERMINABLE: registro ilegible — %s" % exc)
        return 2

    if args.source_id:
        sources = [s for s in sources if s.get("id") == args.source_id]
        if not sources:
            print("NO DETERMINABLE: id %r no esta en el registro" % args.source_id)
            return 2

    print("== check_upstream — %d fuente(s) — registro: %s" % (len(sources), args.registry))
    rc = 0
    n_drift = n_nd = 0
    for src in sources:
        try:
            r, line = check_source(src, timeout=args.timeout)
        except Exception as exc:  # defensa: una fuente rota no tumba el chequeo global
            r, line = 2, "%s: NO DETERMINABLE — error inesperado %s" % (src.get("id", "?"), exc)
        print("[%d] %s" % (r, line))
        rc = max(rc, r)
        n_drift += 1 if r == 1 else 0
        n_nd += 1 if r == 2 else 0
    ok = len(sources) - n_drift - n_nd
    print("RESUMEN: %d alineado(s)/sin-drift · %d drift · %d no-determinable(s) → rc=%d"
          % (ok, n_drift, n_nd, rc))
    if rc == 1:
        print("Siguiente paso: triage de las fuentes en drift segun interop/UPSTREAM.md "
              "(absorcion gated; nunca auto-merge).")
    return rc


if __name__ == "__main__":
    sys.exit(main())
