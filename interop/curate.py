#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""curate.py — Curación parametrizada de ficheros directores por secciones H2.

Kit interop canon v0.9.0 (CONTRACT §21: presupuesto = aviso, no gate). Operativa la
propuesta «CURACION» de ensure.py rotation_proposals() (canon-v0.8.0): archive.py solo
rota STATUS_LOG.md por entradas/fecha; este kit cura CUALQUIER director (STATUS_REPORT.md,
AGENTS.md, ...) moviendo secciones H2 completas a un archivo VERBATIM con manifiesto
sha256. La política la escoge la IA/usuario por iteración y entra como PARÁMETROS
(qué secciones, presupuesto, headroom, destino); el kit no adivina contenido.

Subcomandos
-----------
scan  TARGET [--budget-kb N]
      Tamaño vs presupuesto. Por defecto seed.BUDGETS (fuente única; card-estado de
      proyectos). Un director enriquecido con presupuesto propio (p. ej. el STATUS_REPORT
      del canon: 32 KB, §21) pasa --budget-kb.

plan  TARGET [--budget-kb N] [--strategy largest-first|manual] [--archive-sections T,T]
      [--keep T,T] [--headroom-kb N] [--archive-dir DIR] [--out plan.json]
      Divide en secciones H2 y elige qué archivar; escribe plan JSON; NO toca el target.
        largest-first: archiva de mayor a menor hasta caber en budget-headroom; nunca
                       archiva los títulos de --keep.
        manual:        archiva exactamente --archive-sections (títulos únicos).
      El plan guarda sha256 del target: si cambia después, apply lo rehúsa (stale).

apply PLAN.json --yes
      Ejecuta el plan SOLO con --yes (P3: mover contenido requiere aprobación usuario).
      Orden seguro: copia pre-rotación íntegra -> archivo verbatim + manifiesto ->
      verificación no-pérdida -> reescribe target (preámbulo + keeps + puntero al
      archivo). Nunca borra; si la verificación falla NO reescribe (exit 2).

Precedentes: rotación 2 §21 de este canon (continuaciones 8->13-ter) y curación
Buscatron (cont. 13). UTF-8; saltos de línea NO normalizados (newline='').
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
try:
    from seed import BUDGETS  # fuente única de presupuestos por defecto (§21)
except Exception:  # pragma: no cover - el kit está siempre presente
    BUDGETS = {}

TOOL = "curate.py"
VERSION = 1


class CurateError(Exception):
    pass


def _sha_text(t):
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def _bytes(t):
    return len(t.encode("utf-8"))


def read_text(path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


def write_text(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def split_sections(text):
    """Divide en (preámbulo, secciones H2). Sin pérdida: preámbulo + chunks == text."""
    starts = [m.start() for m in re.finditer(r"(?m)^## ", text)]
    if not starts:
        raise CurateError("El target no tiene secciones H2 ('## '): nada que curar.")
    bounds = starts + [len(text)]
    preamble = text[: starts[0]]
    sections = []
    for i in range(len(starts)):
        chunk = text[bounds[i]: bounds[i + 1]]
        title = chunk.splitlines()[0][3:].strip()
        sections.append({"title": title, "text": chunk})
    return preamble, sections


def status_line(size, budget_bytes):
    """Línea de gate en formato seed.py: 'X KB / Y KB  OK|SOBRE (xN.N)'."""
    if size <= budget_bytes:
        return "%d KB / %d KB  OK" % (size // 1024, budget_bytes // 1024)
    return "%d KB / %d KB  SOBRE (x%.1f)" % (
        size // 1024, budget_bytes // 1024, size / float(budget_bytes))


def resolve_budget(basename, budget_kb):
    if budget_kb is not None:
        return budget_kb * 1024
    if basename in BUDGETS:
        return BUDGETS[basename]
    raise CurateError(
        "Sin presupuesto para %s (no está en seed.BUDGETS): pasa --budget-kb." % basename)


def choose_sections(preamble, sections, budget_bytes, strategy,
                    keep_titles=(), archive_titles=(), headroom_bytes=0):
    """Política pura: devuelve (keep_idx, archive_idx) en orden original."""
    titles = [s["title"] for s in sections]
    sizes = [_bytes(s["text"]) for s in sections]
    keep_set = set(keep_titles)
    unknown = keep_set - set(titles)
    if unknown:
        raise CurateError("Títulos --keep inexistentes: %s" % sorted(unknown))
    if strategy == "manual":
        if not archive_titles:
            raise CurateError("--strategy manual requiere --archive-sections con títulos.")
        archive_idx = set()
        for t in archive_titles:
            matches = [i for i, ti in enumerate(titles) if ti == t]
            if len(matches) != 1:
                raise CurateError("Título %r no existe o es ambiguo (%d coincidencias)."
                                  % (t, len(matches)))
            archive_idx.update(matches)
        archive_idx = sorted(archive_idx)
        keep_idx = [i for i in range(len(sections)) if i not in archive_idx]
        return keep_idx, archive_idx
    if strategy == "largest-first":
        goal = max(0, budget_bytes - headroom_bytes)
        cur = _bytes(preamble) + sum(sizes)
        archive_idx = []
        for i in sorted(range(len(sections)), key=lambda i: -sizes[i]):
            if cur <= goal:
                break
            if titles[i] in keep_set:
                continue
            archive_idx.append(i)
            cur -= sizes[i]
        archive_idx.sort()
        keep_idx = [i for i in range(len(sections)) if i not in archive_idx]
        return keep_idx, archive_idx
    raise CurateError("strategy desconocida: %r" % strategy)


def _paths(target_path, archive_dir, date_s):
    stem = os.path.splitext(os.path.basename(target_path))[0]
    archive_path = os.path.join(archive_dir, "%s_curate_%s.md" % (stem, date_s))
    manifest_path = os.path.join(archive_dir, "%s_curate_%s.manifest.json" % (stem, date_s))
    pre_copy_path = os.path.join(archive_dir, "%s_pre_curate_%s.md" % (stem, date_s))
    return archive_path, manifest_path, pre_copy_path


def build_plan(text, target_path, budget_bytes, strategy="largest-first",
               keep_titles=(), archive_titles=(), headroom_bytes=0, archive_dir=None):
    """Plan determinista. NO toca disco (puro respecto al FS)."""
    preamble, sections = split_sections(text)
    keep_idx, archive_idx = choose_sections(preamble, sections, budget_bytes,
                                            strategy, keep_titles, archive_titles,
                                            headroom_bytes)
    if not archive_idx:
        raise CurateError("Nada que curar: el target (%d B) ya cabe en presupuesto "
                          "(%d B) con esta política." % (_bytes(text), budget_bytes))
    now = datetime.datetime.now(datetime.timezone.utc)
    date_s = now.strftime("%Y%m%d")
    archive_dir = archive_dir or os.path.join(
        os.path.dirname(os.path.abspath(target_path)), "archive")
    archive_path, manifest_path, pre_copy_path = _paths(target_path, archive_dir, date_s)
    archive_set = set(archive_idx)
    plan = {
        "version": VERSION,
        "tool": TOOL,
        "created_utc": now.isoformat(timespec="seconds"),
        "target": os.path.abspath(target_path),
        "target_sha256": _sha_text(text),
        "budget_bytes": budget_bytes,
        "headroom_bytes": headroom_bytes,
        "strategy": strategy,
        "preamble_sha256": _sha_text(preamble),
        "sections": [
            {"title": s["title"], "bytes": _bytes(s["text"]),
             "sha256": _sha_text(s["text"]),
             "action": "archive" if i in archive_set else "keep"}
            for i, s in enumerate(sections)
        ],
        "archive_path": archive_path,
        "manifest_path": manifest_path,
        "pre_copy_path": pre_copy_path,
    }
    return plan


def render_pointer(plan, archive_rel, manifest_rel):
    n = sum(1 for s in plan["sections"] if s["action"] == "archive")
    kb = sum(s["bytes"] for s in plan["sections"] if s["action"] == "archive") // 1024
    day = plan["created_utc"][:10]
    return ("> [curate %s] %d secciones (%d KB) archivadas verbatim -> %s "
            "· manifiesto: %s" % (day, n, kb, archive_rel, manifest_rel))


def apply_plan(plan, yes=False):
    """Ejecuta un plan. Solo con yes=True (P3). Nunca borra; verifica no-pérdida
    ANTES de reescribir el target. Devuelve dict con ok/errors/new_size/..."""
    if not yes:
        raise CurateError("apply requiere --yes (P3: mover contenido requiere "
                          "aprobación del usuario).")
    target = plan["target"]
    text = read_text(target)
    if _sha_text(text) != plan["target_sha256"]:
        raise CurateError("Plan OBSOLETO: el target cambió desde el plan (sha256). "
                          "Regenerar con plan.")
    preamble, sections = split_sections(text)
    if len(sections) != len(plan["sections"]):
        raise CurateError("El número de secciones cambió desde el plan.")
    for sec, psec in zip(sections, plan["sections"]):
        if sec["title"] != psec["title"] or _sha_text(sec["text"]) != psec["sha256"]:
            raise CurateError("Secciones cambiadas desde el plan (%r)." % psec["title"])
    archive_idx = [i for i, p in enumerate(plan["sections"]) if p["action"] == "archive"]
    archive_set = set(archive_idx)
    keep_idx = [i for i in range(len(sections)) if i not in archive_set]
    for p in (plan["archive_path"], plan["manifest_path"], plan["pre_copy_path"]):
        if os.path.exists(p):
            raise CurateError("Ya existe %s — no se pisa historia; regenerar el plan."
                              % os.path.basename(p))
    os.makedirs(os.path.dirname(plan["archive_path"]), exist_ok=True)
    # 1) copia pre-rotación íntegra
    write_text(plan["pre_copy_path"], text)
    # 2) archivo verbatim (header + chunks originales intactos)
    tdir = os.path.dirname(target)
    archive_rel = os.path.relpath(plan["archive_path"], tdir).replace(os.sep, "/")
    manifest_rel = os.path.relpath(plan["manifest_path"], tdir).replace(os.sep, "/")
    header = ("# Archivo curado — %s\n\n"
              "> Generado por %s el %s (estrategia %s). Secciones movidas VERBATIM\n"
              "> de %s (presupuesto %d B). Manifiesto sha256: %s\n\n"
              % (os.path.basename(target), TOOL, plan["created_utc"],
                 plan["strategy"], target, plan["budget_bytes"], manifest_rel))
    archive_text = header + "".join(sections[i]["text"] for i in archive_idx)
    write_text(plan["archive_path"], archive_text)
    # 3) nuevo target: preámbulo + puntero + keeps (orden original)
    pointer = render_pointer(plan, archive_rel, manifest_rel)
    if preamble and not preamble.endswith("\n"):
        preamble += "\n"
    if preamble and not preamble.endswith("\n\n"):
        preamble += "\n"
    new_text = preamble + pointer + "\n\n" + "".join(sections[i]["text"]
                                                    for i in keep_idx)
    # 4) verificación no-pérdida ANTES de tocar el target
    errors = []
    for i in archive_idx:
        if sections[i]["text"] not in archive_text:
            errors.append("Sección archivada NO verbatim: %r" % sections[i]["title"])
    if preamble not in new_text:
        errors.append("Preámbulo no conservado en el nuevo target.")
    for i in keep_idx:
        if sections[i]["text"] not in new_text:
            errors.append("Sección keep perdida: %r" % sections[i]["title"])
    new_size = _bytes(new_text)
    if errors:
        return {"ok": False, "errors": errors, "target_written": False,
                "new_size": new_size}
    # 5) manifiesto + target
    manifest = dict(plan)
    manifest.update({
        "archive_sha256": _sha_text(archive_text),
        "pre_copy_sha256": _sha_text(text),
        "archive_bytes": _bytes(archive_text),
        "new_target_bytes": new_size,
        "archived": len(archive_idx),
        "kept": len(keep_idx),
        "verification": "PASS",
        "applied_utc": datetime.datetime.now(
            datetime.timezone.utc).isoformat(timespec="seconds"),
    })
    write_text(plan["manifest_path"],
               json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    write_text(target, new_text)
    return {"ok": True, "errors": [], "target_written": True, "new_size": new_size,
            "over_budget": new_size > plan["budget_bytes"],
            "archive_path": plan["archive_path"],
            "manifest_path": plan["manifest_path"],
            "pre_copy_path": plan["pre_copy_path"]}


# ---------------------------------------------------------------- CLI

def cmd_scan(args):
    text = read_text(args.target)
    budget = resolve_budget(os.path.basename(args.target), args.budget_kb)
    size = _bytes(text)
    print("%-36s %s" % (os.path.basename(args.target), status_line(size, budget)))
    return 0


def cmd_plan(args):
    text = read_text(args.target)
    budget = resolve_budget(os.path.basename(args.target), args.budget_kb)
    keep = [t.strip() for t in (args.keep or "").split(",") if t.strip()]
    arch = [t.strip() for t in (args.archive_sections or "").split(",") if t.strip()]
    plan = build_plan(text, args.target, budget, args.strategy, keep, arch,
                      args.headroom_kb * 1024, args.archive_dir)
    if args.out:
        write_text(args.out, json.dumps(plan, indent=2, ensure_ascii=False) + "\n")
        print("plan escrito: %s" % args.out)
    else:
        print(json.dumps(plan, indent=2, ensure_ascii=False))
    size = _bytes(text)
    print("-- %s | %s | estrategia %s" % (os.path.basename(args.target),
                                          status_line(size, budget), plan["strategy"]))
    for s in plan["sections"]:
        print("   [%-7s] %-24s %6d B" % (s["action"], s["title"][:24], s["bytes"]))
    projected = size - sum(s["bytes"] for s in plan["sections"]
                           if s["action"] == "archive")
    aviso = "" if projected <= budget else "  AVISO: sigue SOBRE (§21: aviso, no gate)"
    print("-- proyección: %d B (presupuesto %d B)%s" % (projected, budget, aviso))
    print("-- destino: %s" % plan["archive_path"])
    return 0


def cmd_apply(args):
    with open(args.plan, "r", encoding="utf-8") as f:
        plan = json.load(f)
    try:
        res = apply_plan(plan, yes=args.yes)
    except CurateError as e:
        print("curate: ERROR: %s" % e, file=sys.stderr)
        return 1
    if res["ok"]:
        extra = ", AVISO sigue SOBRE (§21)" if res["over_budget"] else ""
        print("curate: OK — target reescrito (%d B, presupuesto %d B%s)"
              % (res["new_size"], plan["budget_bytes"], extra))
        print("   archivo:    %s" % res["archive_path"])
        print("   manifiesto: %s" % res["manifest_path"])
        print("   pre-copia:  %s" % res["pre_copy_path"])
        return 0
    print("curate: VERIFICACIÓN NO-PÉRDIDA FALLÓ — target NO reescrito:",
          file=sys.stderr)
    for e in res["errors"]:
        print("   - %s" % e, file=sys.stderr)
    return 2


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="curate.py",
        description="Curación parametrizada de directores por secciones H2 (§21).")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("scan", help="tamaño vs presupuesto")
    p.add_argument("target")
    p.add_argument("--budget-kb", type=int, default=None)

    p = sub.add_parser("plan", help="elige secciones a archivar y escribe plan JSON")
    p.add_argument("target")
    p.add_argument("--budget-kb", type=int, default=None)
    p.add_argument("--strategy", choices=["largest-first", "manual"],
                   default="largest-first")
    p.add_argument("--archive-sections", default="",
                   help="CSV de títulos (obligatorio con strategy manual)")
    p.add_argument("--keep", default="", help="CSV de títulos protegidos")
    p.add_argument("--headroom-kb", type=int, default=0)
    p.add_argument("--archive-dir", default=None)
    p.add_argument("--out", default=None, help="escribir plan JSON aquí (si no, stdout)")

    p = sub.add_parser("apply", help="ejecuta el plan (solo con --yes)")
    p.add_argument("plan")
    p.add_argument("--yes", action="store_true")

    args = ap.parse_args(argv)
    try:
        if args.cmd == "scan":
            return cmd_scan(args)
        if args.cmd == "plan":
            return cmd_plan(args)
        return cmd_apply(args)
    except CurateError as e:
        print("curate: ERROR: %s" % e, file=sys.stderr)
        return 1
    except OSError as e:
        print("curate: ERROR: %s" % e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
