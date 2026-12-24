#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""archive.py — rotación de STATUS_LOG.md (Plan §5, 2026-12-10).

Subcomando del kit interop. Mueve entradas viejas de STATUS_LOG.md a
`docs/history/archive/` para que el log activo respete los presupuestos
(retención ~90 días + tope de tamaño) sin perder nada.

Uso: python archive.py <project> [opts]

  --apply              ejecuta la rotación (si no, solo propone: TRIAL)
  --retention-days N   entrada vieja N días -> archivar (default 90)
  --headroom-kb N      mantén el log activo <= budget-N KB (default 0: solo si excede)

Politica (en orden, lo primero que decide manda):
  1. RETENCION: entradas con fecha < (hoy - N días) se archivan.
  2. PRESUPUESTO: si tras retención el log sigue > (budget - headroom),
     se archivan las entradas más viejas restantes (el log es nuevo-primero,
     así que se recorta desde el final) hasta entrar en presupuesto.

Garantías:
  - NUNCA se pierde contenido: lo archivado se mueve a docs/history/archive/
    y el original sigue en git (reversible).
  - Las secciones SIN fecha (cabeceras de referencia tipo "Resumen", "Calidad")
    nunca se archivan: son contexto vivo, no sesiones.
  - El preámbulo (# cabecera del log) siempre se conserva.
  - Idempotente: si nada cumple las claves de rotación, no toca nada.
  - Sin operaciones git destructivas.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

ENGINE = "archive v1 (rotación de log, 2026-12-10)"
DATE_RE = re.compile(r"\b(20\d\d-\d\d-\d\d)\b")
HEADER_RE = re.compile(r"^##\s")


def utcnow():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def size_bytes(p):
    return os.path.getsize(p) if os.path.exists(p) else 0


def load_budgets():
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import seed
        return seed.BUDGETS["STATUS_LOG.md"]
    except (ImportError, KeyError):
        return 200 * 1024


def entry_date(text):
    """Fecha (YYYY-MM-DD) de una entrada; None si sin fecha.
    Busca primero en la cabecera, luego en las primeras líneas del cuerpo."""
    lines = text.split("\n")
    head = lines[0] if lines else ""
    m = DATE_RE.search(head)
    if m:
        return m.group(1)
    for ln in lines[1:6]:
        m = DATE_RE.search(ln)
        if m:
            return m.group(1)
    return None


def parse_log(content):
    """Divide STATUS_LOG.md en (preámbulo, [entrada...]).
    Cada entrada = texto completo de su sección (cabecera ## + cuerpo),
    en orden original (nuevo-primero)."""
    lines = content.split("\n")
    first_hdr = next((i for i, ln in enumerate(lines) if HEADER_RE.match(ln)), None)
    if first_hdr is None:
        return "\n".join(lines), []
    preamble = "\n".join(lines[:first_hdr])
    entries = []
    cur = []
    for ln in lines[first_hdr:]:
        if HEADER_RE.match(ln) and cur:
            entries.append("\n".join(cur))
            cur = []
        cur.append(ln)
    if cur:
        entries.append("\n".join(cur))
    return preamble, entries


def archive_path(project, month):
    d = os.path.join(project, "docs", "history", "archive")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "STATUS_LOG_%s.md" % month)


def log_event(project, ev):
    base = os.path.join(project, "skill_state", "events")
    os.makedirs(base, exist_ok=True)
    path = os.path.join(base, "events.jsonl")
    n = 1
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            m = re.search(r'"id":\s*"e-(\d{8})-(\d{3})"', line)
            if m:
                n = max(n, int(m.group(2)) + 1)
    ev["id"] = "e-%s-%03d" % (datetime.now(timezone.utc).strftime("%Y%m%d"), n)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(ev, ensure_ascii=False) + "\n")
    return ev["id"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--apply", action="store_true", help="ejecuta (si no, solo propone)")
    ap.add_argument("--retention-days", type=int, default=90)
    ap.add_argument("--headroom-kb", type=int, default=0)
    a = ap.parse_args()
    project = os.path.abspath(a.project)
    log = os.path.join(project, "STATUS_LOG.md")
    if not os.path.exists(log):
        print("ARCHIVE-FAIL: STATUS_LOG.md no existe")
        return 1

    budget = load_budgets()
    target = budget - a.headroom_kb * 1024
    today = datetime.now(timezone.utc).date()
    cutoff = today - timedelta(days=a.retention_days)

    with open(log, encoding="utf-8") as _f:
        content = _f.read()
    preamble, entries = parse_log(content)
    live = size_bytes(log)

    print("== archive.py - rotación de STATUS_LOG.md ==")
    print("proyecto:  " + project)
    print("log actual: %d B (presupuesto %d KB, headroom %d KB -> objetivo %d B)"
          % (live, budget // 1024, a.headroom_kb, target))
    print("corte retención: < %s (hoy %s - %d d)" % (cutoff.isoformat(), today.isoformat(), a.retention_days))
    print("entradas totales: %d" % len(entries))

    # 1. Retención
    keep_ret = []
    archived_ret = []
    for e in entries:
        d = entry_date(e)
        if d and d < cutoff.isoformat():
            archived_ret.append((e, d))
        else:
            keep_ret.append(e)

    # 2. Presupuesto (archiva las MAS VIEJAS por fecha). El orden
    #    nuevo-primero NO esta garantizado en logs reales (Muxeator
    #    2026-12-18: lo mas reciente estaba al final de la lista), asi que
    #    el recorte se decide por FECHA, no por posicion. Las entradas sin
    #    fecha nunca se archivan (politica: son contexto vivo).
    keep = list(keep_ret)
    archived_budget = []
    if live > target:
        sizes = [len(e.encode("utf-8")) + 2 for e in keep]
        dates = [entry_date(e) or "" for e in keep]
        total = len(preamble.encode("utf-8")) + sum(sizes)
        order = sorted((k for k, d in enumerate(dates) if d), key=lambda k: dates[k])
        drop = set()
        for k in order:
            if total <= target:
                break
            drop.add(k)
            total -= sizes[k]
        archived_budget = [(keep[k], dates[k] or "?") for k in sorted(drop)]
        keep = [e for k, e in enumerate(keep) if k not in drop]

    archived = archived_ret + archived_budget
    months = {}
    for e, d in archived:
        key = d[:7] if len(d) == 10 else "?"
        months.setdefault(key, []).append(e)

    print("")
    print("-- candidates --")
    print("  por retención: %d" % len(archived_ret))
    print("  por presupuesto: %d" % len(archived_budget))
    print("  TOTAL a archivar: %d | se conservan: %d" % (len(archived), len(keep)))
    for d in sorted(months):
        print("     -> docs/history/archive/STATUS_LOG_%s.md  (%d entradas)" % (d, len(months[d])))
    if not archived:
        print("\nARCHIVE: nada que rotar (log dentro de presupuesto y retención). No se toca nada.")
        return 0

    new_log = preamble + "\n\n" + "\n\n".join(keep) if keep else preamble
    new_size = len(new_log.encode("utf-8"))
    print("\nlog activo tras rotación: %d B (presupuesto %d B) -> %s"
          % (new_size, budget, "OK" if new_size <= budget else "SOBRE"))

    if not a.apply:
        print("\nTRIAL: sin cambios (ejecuta --apply para rotar).")
        return 0

    # escribir archivos de archive (por mes)
    for d, ents in sorted(months.items()):
        path = archive_path(project, d)
        block = "\n\n".join(ents) + "\n"
        if os.path.exists(path):
            with open(path, encoding="utf-8") as _f:
                old = _f.read()
            if block in old:
                continue  # ya archivado, idempotente
            block = old + "\n" + block
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write("# STATUS_LOG archivado — %s\n\n> Extraído de STATUS_LOG.md por archive.py (%s).\n\n%s"
                    % (d, utcnow(), block))
        os.replace(tmp, path)
        print("ARCHIVADO: docs/history/archive/STATUS_LOG_%s.md (%d entradas, %d B)"
              % (d, len(ents), size_bytes(path)))

    # reescribir log activo (atómico)
    tmp = log + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(new_log)
    os.replace(tmp, log)
    print("LOG ACTIVO: reescrito a %d B (%d entradas conservadas)"
          % (size_bytes(log), len(keep)))

    eid = log_event(project, {
        "at": utcnow(), "type": "log_rotate", "actor": "archive",
        "intent": "budget_retention",
        "evidence": {"before": live, "after": size_bytes(log),
                     "budget": budget, "cutoff": cutoff.isoformat()},
        "action": "%d entradas archivadas (%s)" % (len(archived), ", ".join(sorted(months))),
        "next_step": "log activo dentro de presupuesto",
    })
    print("EVENTO: %s registrado en skill_state/events/events.jsonl" % eid)
    print("\nAPLICADO. Reversible via git / docs/history/archive/.")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except (AttributeError, OSError):
        pass
    sys.exit(main())
