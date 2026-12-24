#!/usr/bin/env python
"""hygiene.py — Higene del espacio de trabajo para cualquier proyecto (kit interop).

Estandariza la distribución de ficheros/directorios y aísla la basura (scratch)
acumulada por iteraciones de desarrollo. Seguridad por diseño: NUNCA borra
directamente; mueve a cuarentena con manifiesto y permite devolver.

Uso:
  python hygiene.py report  <proyecto>            # auditoría layout + scratch (sin cambios)
  python hygiene.py sweep   <proyecto>            # previsualiza cuarentena (dry-run por defecto)
  python hygiene.py sweep   <proyecto> --apply    # mueve scratch antigua a cuarentena
  python hygiene.py sweep   <proyecto> --apply --max-age-days 3
  python hygiene.py quarantine-tmp <proyecto>          # dry-run: skills tmp-* expiradas (§20)
  python hygiene.py quarantine-tmp <proyecto> --apply  # las mueve a cuarentena (reversible)
  python hygiene.py restore <proyecto> --latest   # devuelve la última cuarentena
  python hygiene.py purge   <proyecto>            # borra cuarentenas más antiguas que la retención
  python hygiene.py auto    <proyecto>            # sweep --apply + purge (lo invoca ensure.py)
  python hygiene.py restore <proyecto> --list     # inventario de cuarentenas (manifiestos)

Config opcional por proyecto: <proyecto>/hygiene.json (merge sobre defaults).
Eventos JSONL (skill_state/events): hygiene_sweep / hygiene_tmp_quarantine / hygiene_restore / hygiene_purge.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import shutil
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.abspath(__file__))
RAILS = [
    "README.md", "AGENTS.md", "STATUS_REPORT.md", "PROJECT_MAP.md", "CONTEXT_INDEX.md",
    "PROJECT_STRUCTURE.md", "ARCHITECTURE.md", "DEPENDENCIES.md", "CONTRIBUTING.md",
    "ATTRIBUTION.md", "PROJECT_CONTEXT_ANCHOR.md", "PROJECT_CONTEXT_ANCHOR.json",
    "PROJECT_CONTEXT_ANCHOR.sha256", "LICENSE", "CHANGELOG.md",
]
DEFAULTS = {
    "scratch_patterns": ["_*.txt", "_*.log", "_*.html", "_*.tmp", "*.tmp", "*.bak",
                          "*.orig", "*.rej", "*.swp", "*~", "tmp_*", "scratch_*"],
    "sweep_dirs": ["__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache"],
    "protect": [".git", ".agents", "skill_state", "node_modules", ".venv", "venv",
                ".tox", ".conda", ".cache", "dist", "build", ".idea", ".vscode",
                ".unsloth*",  # entornos/adjuntos de Unsloth Studio: nunca tocar
                "quarantine", "archive",  # lotes los gestiona purge; archive = historia inmutable
            ],
    "allowed_roots": RAILS + [
        "pyproject.toml", "package.json", "requirements.txt", "Makefile",
        "docker-compose.yml", ".editorconfig", ".gitignore", ".gitattributes",
        "src", "web", "tests", "docs", "scripts", "qa", "skill_state", "tools",
        "assets", "data", "interop", ".agents", ".git", "node_modules", ".venv",
        "venv", "build", "dist", ".github", ".vscode", ".idea",
        "skills", "quarantine", "archive", "hygiene.json",
    ],
    "max_age_days": 7,
    "quarantine_retention_days": 30,
    # v2 (P1 2026-12-18): directorios-artefacto con edad propia. Cada entrada
    # {"pattern": fnmatch sobre ruta relativa ("*" cruza /), "max_age_days": N}.
    # Se cuarentenan los FICHEROS vencidos de su interior; el directorio se conserva.
    "artifact_dirs": [],
    # purge de cuarentenas vencidas automáticamente en cada ensure (manual: purge)
    "purge_auto": True,
    # tope de KB por fichero director de lectura obligatoria (aviso en report; §21)
    "read_budget_kb": {
        "STATUS_LOG.md": 200, "AGENTS.md": 48, "PROJECT_MAP.md": 64,
        "PROJECT_MAP.json": 96, "PROJECT_STRUCTURE.md": 48, "DEPENDENCIES.md": 40,
        "README.md": 40, "ARCHITECTURE.md": 32, "STATUS_REPORT.md": 32,
        "CONTEXT_INDEX.md": 8, "CONTRIBUTING.md": 16, "CHANGELOG.md": 16,
    },
}


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_config(project):
    cfg = dict(DEFAULTS)
    p = os.path.join(project, "hygiene.json")
    if os.path.exists(p):
        try:
            extra = json.load(open(p, encoding="utf-8"))
            for k, v in extra.items():
                if k.endswith("_add") and isinstance(v, list):
                    # merge union: conserva los defaults del kit y añade los del proyecto
                    cfg[k[:-4]] = list(dict.fromkeys(list(cfg.get(k[:-4], [])) + v))
                else:
                    cfg[k] = v
        except (json.JSONDecodeError, OSError) as e:
            print(f"[hygiene] WARNING: hygiene.json no legible: {e}", file=sys.stderr)
    return cfg


def is_protected(rel, protect):
    parts = rel.split(os.sep)
    return any(any(fnmatch.fnmatch(seg.lower(), pat.lower()) for pat in protect) for seg in parts)


def collect_artifacts(project, cfg):
    """Directorios-artefacto (tmp/, unsloth-tmp/, */tmp/agent-reports/...): cada
    patrón aplica su propia edad. Solo ficheros vencidos de su interior (el directorio
    se conserva); lo protegido manda; primera coincidencia gana (sin anidar)."""
    out, seen = [], set()
    now = datetime.now(timezone.utc).timestamp()
    prot = cfg["protect"]
    specs = [(s.get("pattern", ""), int(s.get("max_age_days", 7)))
             for s in cfg.get("artifact_dirs", []) if isinstance(s, dict) and s.get("pattern")]
    if not specs:
        return out
    for base, dirs, files in os.walk(project):
        rel = os.path.relpath(base, project)
        rel = "" if rel == "." else rel
        if is_protected(rel, prot):
            dirs[:] = []
            continue
        hit = None
        for pat, age in specs:
            if rel and (rel == pat or rel.startswith(pat + os.sep) or fnmatch.fnmatch(rel, pat)):
                hit = (pat, age)
                break
        if hit:
            for f in files:
                p, rf = os.path.join(base, f), os.path.join(rel, f)
                if rf in seen or is_protected(rf, prot) or os.path.islink(p):
                    continue
                try:
                    mt = os.path.getmtime(p)
                except OSError:
                    continue
                if mt < now - hit[1] * 86400:
                    seen.add(rf)
                    out.append((rf, p, False, mt, f"artifact:{hit[0]}"))
            dirs[:] = []  # la unidad es el fichero del directorio-artefacto; no descender
    return out


def collect(project, cfg, max_age):
    """Devuelve candidatos a cuarentena: (rel, abs, isdir, mtime, rule).
    Filtra por edad: global (max_age) para scratch/sweep_dirs; propia por patrón
    para artifact_dirs."""
    out = []
    cutoff = datetime.now(timezone.utc).timestamp() - max_age * 86400
    patterns, sd, prot = cfg["scratch_patterns"], cfg["sweep_dirs"], cfg["protect"]
    for base, dirs, files in os.walk(project):
        rel = os.path.relpath(base, project)
        if rel == ".":
            rel = ""
        for d in list(dirs):
            if is_protected(os.path.join(rel, d) if rel else d, prot):
                dirs.remove(d)
        for d in dirs:
            if d in sd and not is_protected(d, prot):
                try:
                    mt = os.path.getmtime(os.path.join(base, d))
                except OSError:
                    mt = 0
                if mt < cutoff:
                    out.append((os.path.join(rel, d) if rel else d,
                               os.path.join(base, d), True, mt, f"dir:{d}"))
        for f in files:
            if is_protected(os.path.join(rel, f) if rel else f, prot):
                continue
            if any(fnmatch.fnmatch(f.lower(), pat.lower()) for pat in patterns):
                try:
                    mt = os.path.getmtime(os.path.join(base, f))
                except OSError:
                    mt = 0
                if mt < cutoff:
                    out.append((os.path.join(rel, f) if rel else f,
                               os.path.join(base, f), False, mt, f"file:{f}"))
    out.extend(collect_artifacts(project, cfg))
    out.sort(key=lambda x: x[3])
    return out


def report(project, cfg):
    print("== hygiene report ==")
    print("proyecto:", project)
    missing = [r for r in RAILS if not os.path.exists(os.path.join(project, r))]
    print(f"  railes presentes: {len(RAILS) - len(missing)}/{len(RAILS)}",
          ("(faltan: " + ", ".join(missing[:5]) + ("..." if len(missing) > 5 else "")) if missing else "(completos)")
    ss = os.path.join(project, "skill_state")
    std = ["events", "audits", "artifacts", "locks", "profiles", "quarantine"]
    miss_ss = [d for d in std if not os.path.isdir(os.path.join(ss, d))]
    if miss_ss:
        print("  skill_state incompleto:", ", ".join(miss_ss))
    scratch_roots = {f for f in os.listdir(project)
                      if any(fnmatch.fnmatch(f.lower(), pat.lower())
                              for pat in cfg["scratch_patterns"])}
    stray = [e for e in os.listdir(project)
             if e not in set(cfg["allowed_roots"]) and e not in set(cfg["sweep_dirs"])
             and not is_protected(e, cfg["protect"])
             and e not in scratch_roots]
    if stray:
        print("  entradas no estándar en raíz:", ", ".join(stray[:10]), ("..." if len(stray) > 10 else ""))
    items = collect(project, cfg, 0)
    size = sum(os.path.getsize(p) for _, p, d, _, _ in items if os.path.isfile(p))
    oldest = items[0] if items else None
    now_ts = datetime.now(timezone.utc).timestamp()
    aged = [it for it in items if (now_ts - it[3]) / 86400 >= cfg["max_age_days"]]
    print(f"  scratch detectada (inventario): {len(items)} elementos ({size/1024:.0f} KB), "
          f"más antigua: {oldest[0] if oldest else '-'}")
    print(f"  envejecidos >{cfg['max_age_days']}d (accionables con 'sweep --apply'): {len(aged)}")
    arts = [it for it in items if it[4].startswith("artifact:")]
    if arts:
        asz = sum(os.path.getsize(p) for _, p, _, _, _ in arts if os.path.isfile(p))
        print(f"  directorios-artefacto vencidos (edad propia): {len(arts)} ficheros ({asz/1e6:.1f} MB)")
    for it in aged[:10]:
        age = (datetime.now(timezone.utc).timestamp() - it[3]) / 86400
        print(f"    - {it[0]} ({age:.1f} d, {it[4]})")
    over = []
    for name, kb in (cfg.get("read_budget_kb") or {}).items():
        fp = os.path.join(project, name)
        if os.path.isfile(fp):
            sz_kb = os.path.getsize(fp) / 1024
            if sz_kb > kb:
                over.append((name, sz_kb, kb))
    if over:
        print("  sobre presupuesto de lectura (§21):")
        for name, sz_kb, kb in sorted(over, key=lambda x: -x[1]):
            print(f"    - {name}: {sz_kb:.0f} KB > tope {kb} KB")
    return 0


def _quarantine(project, old, event_type="hygiene_sweep"):
    """Mueve candidatos a skill_state/quarantine/<batch>/ con manifiesto.
    Devuelve (moved, batch). Ficheros: shutil.move (mismo volumen, no duplica
    espacio) con fallback copy2+remove si cruzara dispositivos."""
    if not old:
        return 0, "-"
    qroot = os.path.join(project, "skill_state", "quarantine")
    os.makedirs(qroot, exist_ok=True)
    batch = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    bdir = os.path.join(qroot, batch)
    os.makedirs(bdir, exist_ok=True)
    entries = []
    moved = 0
    for rel, path, isdir, mt, rule in old:
        dst = os.path.join(bdir, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if isdir or os.path.islink(path):
            shutil.move(path, dst)
        else:
            try:
                shutil.move(path, dst)
            except (shutil.Error, OSError):
                shutil.copy2(path, dst)
                os.remove(path)
        entries.append({"src": rel, "rule": rule, "age_days": round((datetime.now(timezone.utc).timestamp() - mt) / 86400, 1),
                        "size": os.path.getsize(dst) if not isdir else None, "restored": False})
        moved += 1
    manifest = {"batch_id": batch, "project": project, "created": utc(), "entries": entries}
    json.dump(manifest, open(os.path.join(bdir, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    log_event(project, {"type": event_type, "moved": moved, "batch": batch,
                        "files": [e["src"] for e in entries], "quarantine": os.path.relpath(bdir, project)})
    return moved, batch


def sweep(project, cfg, apply, max_age):
    items = collect(project, cfg, max_age)  # ya filtrados por su regla de edad
    if not apply:
        print("== hygiene sweep (dry-run) ==")
        print(f"  candidatos (scratch >{max_age} d + artefactos con edad propia): {len(items)}")
        for it in items[:40]:
            print(f"    - {it[0]}")
        if len(items) > 40:
            print(f"    ... y {len(items) - 40} más")
        oldest = int((datetime.now(timezone.utc).timestamp() - items[0][3]) / 86400) if items else 0
        print(f"SWEEP DRY-RUN matched={len(items)} oldest={oldest}d batch=-")
        return 0
    moved, batch = _quarantine(project, items)
    oldest_d = int((datetime.now(timezone.utc).timestamp() - items[0][3]) / 86400) if items else 0
    print(f"SWEEP moved={moved} kept=0 batch={batch} oldest={oldest_d}d")
    return 0


def auto(project, cfg, max_age):
    """sweep --apply + purge (si purge_auto): lo invoca ensure.py en cada despliegue.
    Línea final legible por máquina: AUTO sweep_moved=N purge_removed=M batch=..."""
    items = collect(project, cfg, max_age)
    moved, batch = _quarantine(project, items)
    removed = purge_core(project, cfg) if cfg.get("purge_auto", True) else 0
    print(f"AUTO sweep_moved={moved} purge_removed={removed} batch={batch}")
    return 0


def collect_tmp_skills(project):
    """Skills temporales EXPIRADAS con doble gate §20: dir tmp-*, temporary:true
    y tmp-expires anterior a hoy. Devuelve candidatos con el formato de collect():
    (rel, abs, isdir, mtime, rule). Las puertas rotas (tmp-* sin marcador o sin
    tmp-expires) NO se autocuarentenan: skill_audit las marca para veredicto humano."""
    sroot = os.path.join(project, "skills")
    out = []
    if not os.path.isdir(sroot):
        return out
    today = datetime.now(timezone.utc).date()
    for name in sorted(os.listdir(sroot)):
        if not name.startswith("tmp-"):
            continue
        d = os.path.join(sroot, name)
        if not os.path.isdir(d) or os.path.islink(d):
            continue
        p = os.path.join(d, "SKILL.md")
        if not os.path.exists(p):
            continue
        try:
            head = open(p, encoding="utf-8", errors="replace").read(2000)
        except OSError:
            continue
        if not re.search(r"(?m)^temporary:\s*true\s*$", head):
            continue
        m = re.search(r"(?m)^tmp-expires:\s*(\d{4}-\d{2}-\d{2})\s*$", head)
        if not m:
            continue
        try:
            exp = datetime.strptime(m.group(1), "%Y-%m-%d").date()
        except ValueError:
            continue
        if exp < today:
            out.append((f"skills/{name}", d, True, os.path.getmtime(d),
                        f"dir:tmp-expirada:{m.group(1)}"))
    return out


def quarantine_tmp(project, cfg, apply):
    """§20 broza expirada → cuarentena REVERSIBLE (purge la borra tras la retención;
    restore la devuelve). No elimina nada: la eliminación automática de §20 la hace
    quien creó la skill; esto es red de seguridad del kit para broza olvidada."""
    items = collect_tmp_skills(project)
    if not apply:
        print("== hygiene quarantine-tmp (dry-run) ==")
        print(f"  skills tmp-* expiradas (doble gate §20): {len(items)}")
        for it in items[:40]:
            print(f"    - {it[0]}  ({it[4]})")
        print(f"TMPQ DRY-RUN matched={len(items)} batch=-")
        return 0
    moved, batch = _quarantine(project, items, event_type="hygiene_tmp_quarantine")
    print(f"TMPQ moved={moved} batch={batch}")
    return 0


def log_event(project, ev):
    log = os.path.join(project, "skill_state", "events", "events.jsonl")
    try:
        os.makedirs(os.path.dirname(log), exist_ok=True)
        n = 0
        if os.path.exists(log):
            with open(log, encoding="utf-8") as f:
                n = sum(1 for _ in f)
        ev.setdefault("id", f"HYG-{n+1:04d}")
        ev.setdefault("ts", utc())
        ev.setdefault("status", "ok")
        with open(log, "a", encoding="utf-8") as f:
            f.write(json.dumps(ev, ensure_ascii=False) + "\n")
    except OSError as e:
        print(f"[hygiene] WARNING: evento no registrado: {e}", file=sys.stderr)


def restore(project, cfg):
    qroot = os.path.join(project, "skill_state", "quarantine")
    if not os.path.isdir(qroot):
        print("RESTORE moved=0 (sin cuarentena)")
        return 1
    batches = sorted(os.listdir(qroot))
    if not batches:
        print("RESTORE moved=0 (cuarentena vacía)")
        return 1
    batch = batches[-1]
    bdir = os.path.join(qroot, batch)
    man = json.load(open(os.path.join(bdir, "manifest.json"), encoding="utf-8"))
    restored, conflicts = 0, 0
    for e in man["entries"]:
        if e.get("restored"):
            continue
        src = os.path.join(bdir, e["src"])
        dst = os.path.join(project, e["src"])
        if not os.path.exists(src):
            continue
        if os.path.exists(dst):
            conflicts += 1
            continue
        os.makedirs(os.path.dirname(dst) or project, exist_ok=True)
        if e["rule"].startswith("dir:"):
            shutil.copytree(src, dst)
        else:
            shutil.copy2(src, dst)
        e["restored"] = True
        restored += 1
    json.dump(man, open(os.path.join(bdir, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    log_event(project, {"type": "hygiene_restore", "batch": batch, "restored": restored, "conflicts": conflicts})
    print(f"RESTORE moved={restored} conflicts={conflicts} batch={batch}")
    return 0


def purge_core(project, cfg):
    """Borra lotes de cuarentena con manifest más antiguos que la retención.
    Devuelve cuántos lotes eliminó."""
    qroot = os.path.join(project, "skill_state", "quarantine")
    if not os.path.isdir(qroot):
        return 0
    cutoff = datetime.now(timezone.utc).timestamp() - cfg["quarantine_retention_days"] * 86400
    removed = 0
    for b in os.listdir(qroot):
        mpath = os.path.join(qroot, b, "manifest.json")
        if not os.path.exists(mpath):
            continue
        try:
            man = json.load(open(mpath, encoding="utf-8"))
            if datetime.fromisoformat(man["created"]) < datetime.fromtimestamp(cutoff, timezone.utc):
                shutil.rmtree(os.path.join(qroot, b))
                removed += 1
        except (json.JSONDecodeError, KeyError, ValueError, OSError):
            print(f"[hygiene] WARNING: manifest ilegible en {b}", file=sys.stderr)
    if removed:
        log_event(project, {"type": "hygiene_purge", "removed": removed})
    return removed


def purge(project, cfg):
    removed = purge_core(project, cfg)
    print(f"PURGE removed={removed}")
    return 0


def list_batches(project):
    """Inventario de cuarentenas (restore --list): id, creación, ficheros, restaurados."""
    qroot = os.path.join(project, "skill_state", "quarantine")
    batches = sorted(os.listdir(qroot)) if os.path.isdir(qroot) else []
    for b in batches:
        mpath = os.path.join(qroot, b, "manifest.json")
        info = "sin-manifest"
        if os.path.exists(mpath):
            try:
                man = json.load(open(mpath, encoding="utf-8"))
                ents = man.get("entries", [])
                info = (f"created={man.get('created', '?')} ficheros={len(ents)} "
                        f"restaurados={sum(1 for e in ents if e.get('restored'))}")
            except (json.JSONDecodeError, OSError):
                info = "manifest-ilegible"
        print(f"  {b}: {info}")
    print(f"LIST batches={len(batches)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Higiene del espacio de trabajo (kit interop)")
    ap.add_argument("command", choices=["report", "sweep", "quarantine-tmp", "restore", "purge", "auto"])
    ap.add_argument("project")
    ap.add_argument("--apply", action="store_true", help="ejecuta sweep (si no, dry-run)")
    ap.add_argument("--max-age-days", type=int, default=None)
    ap.add_argument("--latest", action="store_true", help="restore: última cuarentena (por defecto)")
    ap.add_argument("--list", action="store_true", help="restore: inventaria los lotes de cuarentena")
    a = ap.parse_args()
    project = os.path.abspath(a.project)
    if not os.path.isdir(project):
        print("ERROR: proyecto no encontrado:", project)
        return 1
    cfg = load_config(project)
    max_age = a.max_age_days if a.max_age_days is not None else cfg["max_age_days"]
    if a.command == "report":
        return report(project, cfg)
    if a.command == "sweep":
        return sweep(project, cfg, a.apply, max_age)
    if a.command == "quarantine-tmp":
        return quarantine_tmp(project, cfg, a.apply)
    if a.command == "restore":
        return list_batches(project) if a.list else restore(project, cfg)
    if a.command == "auto":
        return auto(project, cfg, max_age)
    return purge(project, cfg)


if __name__ == "__main__":
    sys.exit(main())
