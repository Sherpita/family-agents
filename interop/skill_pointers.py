#!/usr/bin/env python
"""skill_pointers.py — motor de punteros y merge de specs (CONTRACT v2.4 §15).

P1 del Plan de Workflow Estandar (2026-12-10). Compara skills instaladas por
proyecto (<project>/skills/<name>) contra canon (~/.agents/skills/<name>)
aplicando la politica D2: canon-gana + flag-de-conflicto. Nunca auto-resuelve
en silencio; preserva lo local como artefacto antes de sobreescribir
(SOC-3, reversible via artefacto/git).

Maquina de estados (por skill):
  synced   local == canon                        -> sin accion.
  first    sin registro applied                  -> canon-gana, preserva local
                                                    (copias locales = LEGACY,
                                                     preambulo del canon).
  stale    applied == canon de la ultima sync    -> canon cambio -> canon-gana,
                                                    preserva local.
  conflict local divergia de applied al grabar
           -> adaptacion local                   -> se conserva el local,
                                                    open finding, sin tocar.

El hash excluye directorios de test/scratch para que la basura de canon
(.tmp_tests etc.) no contamine los punteros.

Uso: python skill_pointers.py scan|merge|report <ruta-proyecto> [--canon ROOT]
"""
import argparse, hashlib, json, os, re, shutil, sys
from datetime import datetime, timezone

ENGINE = "skill_pointers v1 (P1, 2026-12-10)"
EXCLUDE_DIRS = {"__pycache__", ".pytest_cache", ".git", "node_modules",
                "dist", "build", ".venv", "venv"}
CANON_ROOT = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills"))


def utcnow():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()


def tree_hash(root):
    """(sha256, {relpath: sha}) excluyendo test/scratch."""
    files = {}
    for base, dirs, fnames in os.walk(root):
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS
                   and not d.startswith(".tmp") and d != "tmp"
                   and not d.startswith("_tmp")]
        for fn in fnames:
            if fn.endswith(".pyc") or fn.endswith(".tmp"):
                continue
            rp = os.path.relpath(os.path.join(base, fn), root)
            files[rp] = sha256_file(os.path.join(base, fn))
    digest = hashlib.sha256()
    for rp in sorted(files):
        digest.update(rp.encode("utf-8"))
        digest.update(files[rp].encode("utf-8"))
    return digest.hexdigest(), files


def canon_skills(canon_root):
    if not os.path.isdir(canon_root):
        return []
    return [d for d in sorted(os.listdir(canon_root))
            if not d.startswith("tmp-")  # §20: temporales no se sincronizan
            and os.path.isfile(os.path.join(canon_root, d, "SKILL.md"))]


def project_skills(project):
    sp = os.path.join(project, "skills")
    if not os.path.isdir(sp):
        return []
    return [d for d in sorted(os.listdir(sp))
            if not d.startswith("tmp-")  # §20: temporales no se sincronizan
            and os.path.isfile(os.path.join(sp, d, "SKILL.md"))]


def load_pointer(p):
    if os.path.exists(p):
        try:
            return json.load(open(p, encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_pointer(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    os.replace(tmp, p)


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


def classify(ptr, canon_sha, local_sha):
    if local_sha == canon_sha:
        return "synced"
    if not ptr or not ptr.get("applied", {}).get("sha256"):
        return "first"
    applied = ptr["applied"]["sha256"]
    canon_at_rec = ptr.get("canon", {}).get("sha256")
    if applied == canon_at_rec:
        return "stale"        # local == canon al grabar; canon ha cambiado
    return "conflict"          # local ya divergia al grabar: conservador


def preserve(project, local_root, local_files):
    """Copia los ficheros locales como artefactos reversibles."""
    adir = os.path.join(project, "skill_state", "artifacts")
    saved = []
    for rp, sha in sorted(local_files.items()):
        src = os.path.join(local_root, rp)
        if not os.path.exists(src):
            continue
        dst = os.path.join(adir, sha[:16] + "." + os.path.basename(rp))
        if not os.path.exists(dst):
            os.makedirs(adir, exist_ok=True)
            shutil.copy2(src, dst)
        saved.append({"file": rp, "sha256": sha,
                       "artifact": os.path.basename(dst)})
    return saved


def apply_canon(canon_root, skill, dst_root, local_files, canon_files):
    copied = 0
    src_root = os.path.join(canon_root, skill)
    for rp, sha in sorted(canon_files.items()):
        if local_files.get(rp) != sha:
            dp = os.path.join(dst_root, rp)
            os.makedirs(os.path.dirname(dp) or dst_root, exist_ok=True)
            shutil.copy2(os.path.join(src_root, rp), dp)
            copied += 1
    orphans = sorted(set(local_files) - set(canon_files))
    return copied, orphans


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["scan", "merge", "report"])
    ap.add_argument("project")
    ap.add_argument("--canon", default=CANON_ROOT)
    a = ap.parse_args()
    project = os.path.abspath(a.project)
    canon_root = os.path.abspath(a.canon)
    canon_names = canon_skills(canon_root)
    installed = project_skills(project)
    ptr_dir = os.path.join(project, "skill_state", "skill_pointers")
    now = utcnow()
    actions = {"synced": 0, "aplicados": 0, "conflictos": 0}
    details = []
    for skill in installed:
        ptr_path = os.path.join(ptr_dir, skill + ".json")
        canon_sha, canon_files = tree_hash(os.path.join(canon_root, skill))
        local_sha, local_files = tree_hash(os.path.join(project, "skills", skill))
        ptr = load_pointer(ptr_path)
        status = classify(ptr, canon_sha, local_sha)
        local_root = os.path.join(project, "skills", skill)
        new_ptr = {
            "schema": "skill-pointer.v1", "engine": ENGINE,
            "skill": skill, "project": project,
            "canon": {"name": skill, "root": canon_root,
                      "sha256": canon_sha, "file_count": len(canon_files)},
            "local": {"sha256": local_sha, "file_count": len(local_files)},
            "status": status, "pointed_at": ptr.get("pointed_at", now),
            "updated": now,
        }
        if status == "synced":
            actions["synced"] += 1
            new_ptr["applied"] = {"sha256": local_sha, "at": now}
            save_pointer(ptr_path, new_ptr)
            continue
        if status in ("first", "stale"):
            saved = preserve(project, local_root, local_files)
            copied, orphans = apply_canon(canon_root, skill, local_root,
                                           local_files, canon_files)
            log_event(project, {
                "at": now, "type": "spec_sync", "actor": "skill_pointers",
                "intent": "canon_wins", "skill": skill,
                "evidence": {"local": local_sha,
                               "applied": ptr.get("applied", {}).get("sha256"),
                               "canon": canon_sha},
                "action": "aplicado canon (%d ficheros) con preservacion" % copied,
                "preserved": saved,
                "next_step": "drift resuelto; canon-gana D2",
            })
            new_ptr["applied"] = {"sha256": canon_sha, "at": now}
            new_ptr["preserved"] = saved
            new_ptr["status"] = "synced"
            save_pointer(ptr_path, new_ptr)
            actions["aplicados"] += 1
            details.append("%s: %s (canon %s... preservado en artifacts)"
                           % (skill, status, canon_sha[:8]))
            continue
        # conflict: se conserva el local, se senala
        new_ptr["status"] = "conflict"
        new_ptr["flagged"] = ["posible adaptacion local: migrar a skill_state/profiles/"]
        save_pointer(ptr_path, new_ptr)
        log_event(project, {
            "at": now, "type": "spec_sync", "actor": "skill_pointers",
            "intent": "flag_conflict", "skill": skill,
            "evidence": {"local": local_sha,
                           "applied": ptr.get("applied", {}).get("sha256"),
                           "canon": canon_sha},
            "action": "conflict reportado; local conservado (D2: no aplasta)",
            "next_step": "revision manual o migracion a perfil",
        })
        actions["conflictos"] += 1
        details.append("%s: CONFLICTO (local divergia; se conserva)" % skill)
    if a.cmd == "report":
        if not installed:
            print("SKILL-POINTERS: sin skills instaladas (canon: %d)"
                  % len(canon_names))
            return 0
        for d in details or ["SKILL-POINTERS: %d skills, %d synced"
                              % (len(installed), actions["synced"])]:
            print(d)
        return 0
    if not installed:
        print("SKILL-POINTERS: sin skills instaladas (canon: %d)"
              % len(canon_names))
        return 0
    print("SKILL-POINTERS: %d skills instaladas | %d en conflicto | %d aplicados"
          % (len(installed), actions["conflictos"], actions["aplicados"]))
    for d in details:
        print("  -", d)
    return 1 if actions["conflictos"] else 0


if __name__ == "__main__":
    sys.exit(main())
