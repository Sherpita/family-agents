#!/usr/bin/env python
"""ensure.py — despliegue automático del kit (CONTRACT v2.4 §12).

Uso: python ensure.py <ruta-del-proyecto> [--no-rails]
verify -> repara si falta/parcial/corrupto -> agentsmd ensure (propuesta) -> railes -> higiene -> resumen.
Los railes (Project Rails Base v1.0.0) se auditan y despliegan AUTOMATICAMENTE
si faltan, estan parciales o corruptos; --no-rails desactiva ese paso.
--rails sigue admitido (explicito, inofensivo).
--apply-hooks inyecta/repara el bloque interop-bootstrap
  (CONTRACT v2.4 §17) en skills canon; opt-in, no por defecto.
--entry / --snapshot / --recover: canonización del ciclo (P3).
  --entry y --recover son read-only y cortocircuitan el despliegue.
"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
REQUIRED_KIT = ["CONTRACT.md", "contract.py", "install.py", "verify.py", "schema.universal-state.v2.2.json"]

def run(py, *args):
    r = subprocess.run([sys.executable, py, *args], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, (r.stdout + r.stderr).strip()

def rotation_proposals(seed_out, project, kit_root=ROOT):
    """Propuestas cuando los gates de seed.py muestran ficheros SOBRE (CONTRACT §21).

    Función pura (testeable sin subprocess): escanea las líneas de gates de la
    salida de seed.py (formato "  FICHERO  69 KB / 25 KB SOBRE (x2.8)") y devuelve
    propuestas para el «pendiente:» de ensure. NUNCA ejecuta nada ni auto-apply:
    mover contenido del usuario requiere aprobación por operación (precedente P3;
    §21: presupuesto = aviso, no gate). La repetición entre ejecuciones = SOBRE
    sostenido (idea registrada en Continuación 11; aplicada Continuación 13).
      - STATUS_LOG.md -> archive.py es el dueño (rota logs): comando exacto en
        dry-run con headroom (precedente cont. 11); --apply solo con aprobación.
      - Otros directores -> curate.py es el dueño (canon-v0.9.0): comando exacto
        de plan (no toca el target; presupuesto del gate o seed.BUDGETS); apply
        --yes solo con aprobacion (idea cont. 14, HECHA cont. 15).
    """
    proposals = []
    archive_py = os.path.join(kit_root, "archive.py")
    curate_py = os.path.join(kit_root, "curate.py")
    for line in (seed_out or "").splitlines():
        if "SOBRE" not in line:
            continue
        parts = line.split()
        if not parts:
            continue
        fn = parts[0]
        if fn == "STATUS_LOG.md":
            proposals.append(
                'ROTACION log: %s gate SOBRE -> dry-run: python "%s" "%s" --headroom-kb 20; '
                '--apply SOLO con aprobacion del usuario (archive.py nunca auto-apply; P3, §21)'
                % (fn, archive_py, project))
        else:
            # Presupuesto del gate ("69 KB / 25 KB SOBRE"): si el formato no es
            # parseable, se omite --budget-kb y curate.py usa seed.BUDGETS.
            budget = ""
            try:
                if len(parts) >= 6 and parts[2] == "KB" and parts[3] == "/":
                    budget = " --budget-kb %d" % int(parts[4])
            except ValueError:
                budget = ""
            proposals.append(
                'CURACION: %s gate SOBRE -> dry-run: python "%s" plan "%s" --strategy '
                'largest-first%s --out plan.json (plan no toca el target); apply --yes '
                'SOLO con aprobacion del usuario (curate.py nunca auto-apply; P3, §21: '
                'presupuesto = aviso, no gate)' % (fn, curate_py, project, budget))
    return proposals


def main():
    pos=[a for a in sys.argv[1:] if not a.startswith("--")]
    if not pos:
        # Fail-fast (P6, incidente 2026-12-10): sin ruta explicita NUNCA se despliega.
        # Un default silencioso (cwd) puede tocar el canon o cualquier proyecto.
        print("ERROR: falta la ruta del proyecto. Flags como --help/--apply-hooks no son rutas.")
        print("Uso: python ensure.py <ruta-proyecto> [--apply-hooks] [--no-rails]")
        sys.exit(2)
    project = pos[0]

    # Canonización del ciclo (P3, decisión 2026-12-10): --entry / --snapshot / --recover.
    # --entry y --recover son read-only y cortocircuitan el despliegue (orientación).
    cyc = os.path.join(ROOT, "cycle.py")
    if os.path.exists(cyc):
        if "--entry" in sys.argv[1:]:
            rc_e, out_e = run(cyc, "entry", project)
            print(out_e)
            sys.exit(rc_e)
        if "--recover" in sys.argv[1:]:
            rc_r, out_r = run(cyc, "recover", project)
            print(out_r)
            sys.exit(rc_r)
        if "--snapshot" in sys.argv[1:]:
            note = ""
            if "--note" in sys.argv[1:]:
                i = sys.argv[1:].index("--note")
                if i + 1 < len(sys.argv[1:]) and not sys.argv[1:][i + 1].startswith("--"):
                    note = sys.argv[1:][i + 1]
            rc_s, out_s = run(cyc, "snapshot", project, note)
            print(out_s)
            sys.exit(rc_s)
    # Railes automaticos por defecto (decision 2026-12-08): opt-out con --no-rails
    want_rails = "--rails" in sys.argv[1:] or "--no-rails" not in sys.argv[1:]
    actions, pending = [], []
    rc, out = run(os.path.join(ROOT, "verify.py"), "--project", project)
    if rc != 0 or not os.path.exists(os.path.join(project, "skill_state", "CONTRACT_POINTER.txt")):
        rc2, out2 = run(os.path.join(ROOT, "install.py"), "--project", project)
        actions.append("DEPLOY" if rc2 == 0 else "DEPLOY-FAIL")
        actions.append("(" + ("repair" if rc != 0 else "fresh") + ")")
        pending.append(out2.splitlines()[-1] if out2 else "install ok")
    else:
        actions.append("NO-CHANGE (kit)" if rc == 0 else "REPAIR-NEEDED (kit)")
        if rc != 0:
            rc2, out2 = run(os.path.join(ROOT, "install.py"), "--project", project)
            actions.append("REPAIR" if rc2 == 0 else "REPAIR-FAIL")
            pending.append(out2.splitlines()[-1] if out2 else "install ok")
    if want_rails:
        rails_py = os.path.join(ROOT, "rails", "rails.py")
        if os.path.exists(rails_py):
            rc, out = run(rails_py, "verify", "--project", project)
            if rc == 0:
                actions.append("RAILS: OK")
            else:
                missing = [l.strip().lstrip("- ").strip() for l in out.splitlines() if "missing" in l.lower() or "drift" in l.lower() or "older" in l.lower()]
                rc2, out2 = run(rails_py, "deploy", "--project", project)
                if rc2 == 0:
                    actions.append("RAILS: REPARADO (aditivo)")
                    pending.append("/".join(missing) if missing else "detalles en rails.py deploy")
                    rc3, out3 = run(rails_py, "verify", "--project", project)
                    if rc3 != 0:
                        actions.append("RAILS-VERIFY-FAIL (post-deploy)")
                else:
                    actions.append("RAILS-DEPLOY-FAIL")
        else:
            actions.append("RAILS: SKIP (kit no instalado)")

    # Higiene automática (decisión 2026-12-08): cuarentena de scratch antigua; opt-out --no-hygiene
    if "--no-hygiene" not in sys.argv[1:]:
        hy_py = os.path.join(ROOT, "hygiene.py")
        if os.path.exists(hy_py):
            rc, out = run(hy_py, "auto", project)
            last = out.splitlines()[-1] if out else ""
            if "sweep_moved=" in last:
                n = last.split("sweep_moved=", 1)[1].split()[0]
                m = last.split("purge_removed=", 1)[1].split()[0] if "purge_removed=" in last else "0"
                if n == "0" and m == "0":
                    actions.append("HYGIENE: limpia")
                else:
                    actions.append(f"HYGIENE: cuarentena de {n} ficheros + purga de {m} lotes vencidos (manifest en skill_state/quarantine)")
            elif rc != 0:
                actions.append("HYGIENE-FAIL")
    # Hook de arranque de skills (P2, decisión 2026-12-10): opt-in --apply-hooks.
    # Inyecta el bloque canon §17 en skills canon; el paso de punteros siguiente
    # (P1) lo propaga a las sombras de proyecto. Tocar canon es explicito: no por defecto.
    if "--apply-hooks" in sys.argv[1:]:
        hk_py = os.path.join(ROOT, "hooks.py")
        if os.path.exists(hk_py):
            rc6, out6 = run(hk_py, "apply")
            last6 = out6.splitlines()[-1] if out6 else ""
            actions.append(last6 or "SKILL-HOOKS: ok")
            if rc6 != 0:
                actions.append("SKILL-HOOKS-FAIL")
        # Pin SHA256 del contrato en SKILL.md canónicos (auditoría final 2026-12-10):
        # idempotente, solo escribe si CONTRACT.md cambió.
        rc7, out7 = run(os.path.join(ROOT, "hooks.py"), "sync-sha")
        last7 = out7.splitlines()[-1] if out7 else ""
        actions.append(last7 or "CONTRACT-SHA: ok")
        if rc7 != 0:
            actions.append("CONTRACT-SHA-FAIL")

    # Punteros de skills (P1, decisión 2026-12-10): canon-gana + flag-de-conflicto
    # (CONTRACT v2.4 §15). Preserva lo local como artefacto antes de aplicar.
    # Idempotente; opt-out --no-pointers. Conflictos se reportan sin fallar.
    if "--no-pointers" not in sys.argv[1:]:
        sp_py = os.path.join(ROOT, "skill_pointers.py")
        if os.path.exists(sp_py):
            rc5, out5 = run(sp_py, "merge", project)
            last5 = out5.splitlines()[-1] if out5 else ""
            if rc5 == 0:
                actions.append(last5 or "SKILL-POINTERS: ok")
            elif "conflicto" in (last5 or ""):
                actions.append("SKILL-POINTERS: conflicto reportado")
            else:
                actions.append("SKILL-POINTERS-FAIL")

    # Seed adaptador de directores (decisión 2026-12-10): gates + estado/log + migración sin pérdidas.
    # Idempotente y reversible vía git; opt-out --no-seed. Se ejecuta con --apply (cero manual).
    seed_out = ""
    if "--no-seed" not in sys.argv[1:]:
        seed_py = os.path.join(ROOT, "seed.py")
        if os.path.exists(seed_py):
            rc4, out4 = run(seed_py, project, "--apply")
            seed_out = out4
            last = out4.splitlines()[-1] if out4 else ""
            if rc4 == 0 and "FAIL" not in last:
                if "APLICADO" in last:
                    actions.append("SEED: aplicado (estado/log separados)")
                elif "PROPUESTO" in last:
                    actions.append("SEED: propuesto (sin cambios)")
                else:
                    actions.append("SEED: OK")
            else:
                actions.append("SEED-FAIL")

    # §21 (aviso, no gate): propuestas de rotación/curación cuando los gates de seed
    # muestran SOBRE. NO auto-apply (P3: mover contenido del usuario requiere
    # aprobación por operación). Idea registrada en Continuación 11.
    pending.extend(rotation_proposals(seed_out, project, ROOT))

    rc3, out3 = run(os.path.join(ROOT, "agentsmd.py"), project)
    first = out3.splitlines()[0] if out3 else ""
    actions.append("AGENTS: " + first.replace("ensure: ", ""))
    if "PROPOSE" in first:
        pending.append("propuesta AGENTS.md pendiente de validación del usuario")
    print("== interop ensure ==")
    print("proyecto:", project)
    for a in actions:
        print(" -", a)
    if pending:
        print("pendiente:")
        for p in pending:
            print(" -", p)
    ok = not any("FAIL" in a for a in actions)
    print("OK" if ok else "ERROR")
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
