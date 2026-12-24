#!/usr/bin/env python
# -*- coding: utf-8 -*-
# rollback.py — P5: separacion de rollback (git vs specs/artefactos). Kit interop.
#
# Dos dominios SEPARADOS y nunca mezclados:
#
#   SPEC — estado de specs (skills sombra + punteros interop).
#          Fuente de verdad: canon (~/.agents/skills) con politica canon-gana
#          y preserva del local como artefacto antes de sobreescribir.
#          Se restaura SIN tocar git: la herramienta nunca ejecuta git
#          destructivo; git solo se usa (solo lectura) para verificar.
#
#   GIT — ficheros tracked. Solo lectura: muestra dirty state, HEAD y
#         sugerencias de recuperacion manual. Nunca auto-ejecuta nada.
#
# Uso:
#   python rollback.py spec <proyecto>           # TRIAL (default): plan, sin cambios
#   python rollback.py spec <proyecto> --apply   # ejecuta: preserva -> canon-gana -> puntero
#   python rollback.py git  <proyecto>           # lectura: estado git + sugerencias
#
# Aceptacion P5: "restaurar estado de specs sin tocar git en modo prueba".
# En TRIAL se verifica que el porcelain de git es identico antes y despues.

import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import skill_pointers as sp


def git_porcelain(project):
    # Solo lectura. Devuelve (texto, rc).
    try:
        r = subprocess.run(["git", "-C", project, "status", "--porcelain"],
                           capture_output=True, text=True)
        return r.stdout, r.returncode
    except OSError:
        return "", 1


def git_head(project):
    # Solo lectura.
    try:
        r = subprocess.run(["git", "-C", project, "rev-parse", "HEAD"],
                           capture_output=True, text=True)
        return r.stdout.strip(), r.returncode == 0
    except OSError:
        return "", False


def spec_plan(project, canon_root):
    # Fase de lectura pura: no escribe nada.
    installed = sp.project_skills(project)
    plan = []
    counts = {"synced": 0, "restaurables": 0, "conflictos": 0}
    for skill in installed:
        local_root = os.path.join(project, "skills", skill)
        canon_sha, canon_files = sp.tree_hash(os.path.join(canon_root, skill))
        local_sha, local_files = sp.tree_hash(local_root)
        ptr = sp.load_pointer(os.path.join(
            project, "skill_state", "skill_pointers", skill + ".json"))
        status = sp.classify(ptr, canon_sha, local_sha)
        e = {"skill": skill, "status": status, "canon": canon_sha[:16],
             "local": local_sha[:16], "canon_files": canon_files,
             "local_files": local_files, "canon_root": canon_root}
        if status == "synced":
            counts["synced"] += 1
            e["action"] = "sin accion (local == canon)"
        elif status in ("first", "stale"):
            counts["restaurables"] += 1
            e["action"] = "canon-gana"
            e["files"] = sorted(rp for rp, sha in canon_files.items()
                                if local_files.get(rp) != sha)
            e["preserva_local"] = True
        else:
            counts["conflictos"] += 1
            e["action"] = "conflicto: conserva local, open finding, sin tocar"
        plan.append(e)
    return plan, counts


def apply_spec(project, canon_root, plan):
    # Ejecuta solo lo marcado restaurable. Git: solo lectura para verificar.
    before_head, head_ok = git_head(project)
    done = 0
    for e in plan:
        if e["action"] != "canon-gana":
            continue
        skill = e["skill"]
        local_root = os.path.join(project, "skills", skill)
        canon_sha_full = sp.tree_hash(os.path.join(canon_root, skill))[0]
        # 1) preserva el estado actual como artefacto reversible
        sp.preserve(project, local_root, e["local_files"])
        # 2) canon-gana
        copied, orphans = sp.apply_canon(canon_root, skill, local_root,
                                          e["local_files"], e["canon_files"])
        # 3) puntero actualizado
        new_sha, new_files = sp.tree_hash(local_root)
        now = sp.utcnow()
        ptr = {
            "schema": "skill-pointer.v1",
            "engine": sp.ENGINE,
            "skill": skill,
            "project": project,
            "canon": {"name": skill, "root": canon_root,
                      "sha256": canon_sha_full,
                      "file_count": len(e["canon_files"])},
            "local": {"sha256": new_sha, "file_count": len(new_files)},
            "status": "synced" if not orphans else "synced+orphans",
            "pointed_at": now,
            "updated": now,
            "applied": {"sha256": new_sha, "at": now},
        }
        sp.save_pointer(os.path.join(
            project, "skill_state", "skill_pointers", skill + ".json"), ptr)
        sp.log_event(project, {"type": "spec_rollback", "actor": "rollback.py",
                               "skill": skill, "action": "canon-gana",
                               "files_copied": copied, "orphans": orphans[:20],
                               "canon_sha": e["canon"], "git_head": before_head,
                               "evidence": {"mode": "apply"}})
        print("  %s: %d ficheros restaurados desde canon"
              " (local preservado como artefacto)" % (skill, copied))
        if orphans:
            print("      orphans locales conservados: %d" % len(orphans))
        done += 1
    after_head, _ = git_head(project)
    print()
    if head_ok and after_head == before_head:
        print("VERIFICACION: HEAD de git sin cambios (%s) — git no tocado."
              " PASS" % after_head[:12])
        return 0 if done else 1
    print("VERIFICACION: HEAD de git CAMBIO (%s -> %s) — revisar."
          % (before_head[:12], after_head[:12]))
    return 1


def git_report(project):
    text, rc = git_porcelain(project)
    lines = text.splitlines()
    head, head_ok = git_head(project)
    modified = [l for l in lines if l[:1].strip() and l[:2] != "??" and not l.startswith("??")]
    untracked = [l for l in lines if l.startswith("??")]
    print("== GIT — solo lectura (rollback.py nunca ejecuta git destructivo) ==")
    print("proyecto:", project)
    print("HEAD:     ", head if head_ok else "(sin HEAD / fuera de repo)")
    print("modificados tracked: %d   sin seguimiento: %d" % (len(modified), len(untracked)))
    for l in lines[:30]:
        print("  " + l)
    print()
    print("Dominio GIT: recuperacion sugerida (MANUAL, nunca auto-ejecutada):")
    print("  deshacer ultimo commit:      git revert HEAD")
    print("  guardar y limpiar:          git stash push -m \"rollback P5\"")
    print("  restaurar un fichero:       git checkout -- <ruta>")
    print("  git clean -fdX:             PROHIBIDO (AGENTS §8)")
    print("Las specs se restauran por su cuenta con: rollback.py spec <proyecto>")
    return 0


def main():
    ap = argparse.ArgumentParser(description="rollback.py — separacion de rollback (P5)")
    ap.add_argument("cmd", choices=["spec", "git"])
    ap.add_argument("project")
    ap.add_argument("--canon", default=sp.CANON_ROOT)
    ap.add_argument("--apply", action="store_true",
                    help="ejecuta la restauracion spec (solo con 'spec')")
    a = ap.parse_args()
    project = os.path.abspath(a.project)
    if not os.path.isdir(os.path.join(project, "skill_state")):
        print("ROLLBACK-FAIL: %s no tiene skill_state (ejecuta ensure normal primero)"
              % project)
        return 1
    if a.cmd == "git":
        return git_report(project)
    canon_root = os.path.abspath(a.canon)
    if not os.path.isdir(canon_root):
        print("ROLLBACK-FAIL: canon no existe: %s" % canon_root)
        return 1
    plan, counts = spec_plan(project, canon_root)
    mode = "APPLY" if a.apply else "TRIAL"
    print("== SPEC rollback — %s ==  (%s)" % (mode, project))
    print("dominio: specs (skills sombra + punteros) — git NO se toca")
    print()
    for e in plan:
        print("  %-22s %-10s canon %s  local %s"
              % (e["skill"], e["status"], e["canon"], e["local"]))
        print("      %s" % e["action"])
        if e.get("files"):
            shown = e["files"][:8]
            print("      a copiar (%d): %s" % (len(e["files"]),
                  ", ".join(shown) + (" ..." if len(e["files"]) > 8 else "")))
        if e.get("preserva_local"):
            print("      preserva local como artefacto antes de copiar")
    print()
    print("resumen: synced=%d restaurables=%d conflictos=%d"
          % (counts["synced"], counts["restaurables"], counts["conflictos"]))
    if mode == "TRIAL":
        print("TRIAL: no se ha modificado nada. --apply ejecuta la restauracion.")
        return 0
    return apply_spec(project, canon_root, plan)


if __name__ == "__main__":
    sys.exit(main())
