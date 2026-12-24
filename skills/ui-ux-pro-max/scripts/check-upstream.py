#!/usr/bin/env python3
"""Vigilancia upstream ui-ux-pro-max (in-canon desde 0.4.0, cont. 39).

Compara la ultima release del repo upstream
(https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) contra la version
ingerida en el canon. La version esperada se LEE de NOTICE.md (linea
**Origen:**) para mantener una sola fuente de verdad y no crear estado nuevo.

Uso:
    python scripts/check-upstream.py                     # contra NOTICE.md
    python scripts/check-upstream.py --expect v2.16.0    # override puntual
    python scripts/check-upstream.py --feed <url|file>   # tests offline

Exit codes:
    0  ALINEADO   ultima release == version ingerida (nada que hacer)
    1  DIVERGE    hay release nueva (refresh candidato) o anomaly
                  (upstream por debajo de lo ingerido: verificar)
    2  NO DET.    sin red / feed ilegible / version no encontrada en NOTICE.md

Sin dependencias externas (solo stdlib). El feed es el de releases de GitHub
(releases.atom), que no requiere autenticacion.
"""
import argparse
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
DEFAULT_FEED = "https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/releases.atom"
ATOM = "{http://www.w3.org/2005/Atom}"
# Ancla a la linea **Origen:** de NOTICE.md para no confundir la version
# upstream (2.x) con las versiones del skill (0.x) que aparecen en el titulo.
NOTICE_RE = re.compile(r"\*\*Origen:\*\*[^\n]*?versi[oó]n\s+v?(\d+\.\d+\.\d+)")


def parse_expected_notice(notice_path):
    """Devuelve 'X.Y.Z' desde la linea Origen de NOTICE.md, o None."""
    try:
        text = Path(notice_path).read_text(encoding="utf-8")
    except OSError:
        return None
    m = NOTICE_RE.search(text)
    return m.group(1) if m else None


def fetch_latest_tag(feed, timeout=30):
    """Devuelve el tag de la entrada con <updated> mas reciente del feed."""
    req = urllib.request.Request(feed, headers={"User-Agent": "ui-ux-pro-max-canon-check/0.4"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
    root = ET.fromstring(data)
    entries = root.findall(ATOM + "entry")
    if not entries:
        raise ValueError("feed sin entries")

    def updated(e):
        u = e.find(ATOM + "updated")
        return (u.text or "") if u is not None else ""

    best = max(entries, key=updated)  # defensa: no asumir orden del feed
    t = best.find(ATOM + "title")
    tag = (t.text or "").strip() if t is not None else ""
    if not tag:
        raise ValueError("entry sin <title>")
    return tag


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


def compare(latest_tag, expected):
    """'aligned' | 'newer' | 'older' comparando tuplas de version."""
    a = version_tuple(latest_tag)
    b = version_tuple(expected)
    if a == b:
        return "aligned"
    return "newer" if a > b else "older"


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="check-upstream.py",
        description="Vigilancia upstream ui-ux-pro-max: ultima release vs version ingerida (NOTICE.md).",
    )
    ap.add_argument("--expect", help="version esperada (vX.Y.Z); defecto: leida de NOTICE.md")
    ap.add_argument("--feed", default=DEFAULT_FEED, help="URL del feed (defecto: releases.atom upstream)")
    ap.add_argument("--notice", default=str(SKILL / "NOTICE.md"), help="ruta de NOTICE.md")
    args = ap.parse_args(argv)

    try:
        expected = args.expect or parse_expected_notice(args.notice)
        if not expected:
            print("NO DETERMINABLE: version ingerida no encontrada en %s (linea **Origen:**)." % args.notice)
            return 2
        expected = expected.lstrip("vV")
        latest = fetch_latest_tag(args.feed)
        state = compare(latest, expected)
    except (urllib.error.URLError, OSError, ET.ParseError, ValueError) as exc:
        print("NO DETERMINABLE: %s" % exc)
        return 2

    if state == "aligned":
        print("ALINEADO: ultima release upstream %s == version ingerida v%s (NOTICE.md). Nada que hacer."
              % (latest, expected))
        return 0
    if state == "newer":
        print("NUEVA RELEASE: upstream %s > ingerida v%s. Refresh candidato - receta: NOTICE.md "
              "'Pipeline de refresh del catalogo' (paso 0)." % (latest, expected))
        return 1
    print("ANOMALIA: upstream %s < ingerida v%s. Verificar el feed y la version ingerida antes de actuar."
          % (latest, expected))
    return 1


if __name__ == "__main__":
    sys.exit(main())
