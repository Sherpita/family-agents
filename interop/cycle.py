#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""cycle.py — canonización del ciclo (P3, decisión 2026-12-10).

Subcomandos (redacción fuente única aquí; CONTRACT §14 ENTRY):

  entry <project>            — tarjeta de reenganche read-only (presupuesto <10 KB
                               de lectura): orden de lectura, presupuesto, findings
                               abiertos, punteros, última sesión y siguiente paso.
  snapshot <project> [nota]  — añade 1 línea al tope de STATUS_LOG.md (temp+rename,
                               atómico) y refresca el card vía seed.py --apply.
  recover <project>          — runbook de recovery: detección de estado incompleto
                               (eventos más allá del estado, zonas no cerradas) y
                               reconstrucción guiada desde event-log + artefactos + git.

Uso: python cycle.py <cmd> <project> [opts]
"""
import datetime, hashlib, json, os, re, subprocess, sys


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def size(p):
    try:
        return os.path.getsize(p)
    except OSError:
        return 0


def sha(p):
    try:
        return hashlib.sha256(open(p, "rb").read()).hexdigest()
    except OSError:
        return None


def load_json(p):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def budgets(project):
    # Fuente unica: seed.BUDGETS (espejo del §16 del CONTRACT; anti-deriva en
    # tests/test_budgets_align.py). Sin copia hardcoded: si seed faltara, fallar
    # alto en vez de divergir en silencio (§21: una vista por dato).
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import seed
    B = seed.BUDGETS
    out = []
    for name, cap in sorted(B.items()):
        s = size(os.path.join(project, name))
        out.append((name, s, cap, s <= cap))
    return out


def top_entry(project):
    """(titulo, siguiente) de la entrada más reciente en STATUS_LOG.md (novedad primero)."""
    p = os.path.join(project, "STATUS_LOG.md")
    try:
        t = open(p, encoding="utf-8", errors="replace").read()
    except OSError:
        return ("(sin STATUS_LOG)", "")
    m = re.search(r"^\s*##\s+", t, re.M)
    if not m:
        return ("(sin entradas ##)", "")
    sec = t[m.start():]
    m2 = re.search(r"\n##\s+", sec[3:])
    if m2:
        sec = sec[: m2.start()]
    tm = re.match(r"##\s*([^\n]*)", sec)
    nm = re.search(r"\*\*Siguiente:\*\*\s*([^\n]*)", sec)
    return tm.group(1).strip() if tm else "(sin entradas ##)", nm.group(1).strip() if nm else ""


def entry(project):
    project = os.path.abspath(project)
    sp = os.path.join(project, "skill_state")
    ist = load_json(os.path.join(sp, "interop_state.json")) or {}
    interop = ist.get("interop", {})
    title, nxt = top_entry(project)
    L = [
        "== ENTRY — kit interop (P3) ==",
        "proyecto: " + project,
        "cuándo:   " + utc(),
        "",
        "--- orden de lectura (presupuesto total < 10 KB) ---",
        "1. STATUS_REPORT.md           %7d B  — card de estado (derivado)" % size(os.path.join(project, "STATUS_REPORT.md")),
        "2. STATUS_LOG.md (tope)       %7d B  — última sesión registrada" % size(os.path.join(project, "STATUS_LOG.md")),
        "3. events.jsonl (3 últimas)   %7d B  — qué pasó por último" % size(os.path.join(sp, "events", "events.jsonl")),
    ]
    ptr_dir = os.path.join(sp, "skill_pointers")
    ptrs = sorted(os.listdir(ptr_dir)) if os.path.isdir(ptr_dir) else []
    L += [
        "",
        "--- interop ---",
        "findings abiertos: %s" % interop.get("open_findings", "?"),
        "último evento:     %s" % interop.get("last_event_id", "?"),
        "última sync:       %s" % interop.get("last_sync", "?"),
        "punteros:          %s" % (", ".join(ptrs) or "ninguno"),
        "",
        "--- presupuesto (seed.BUDGETS) ---",
    ]
    for name, s, cap, ok in budgets(project):
        L.append("%-24s %7d/%-7d %s" % (name, s, cap, "OK" if ok else "EXCEDIDO"))
    L += ["", "--- última sesión ---", title, "siguiente: " + (nxt or "— (ver STATUS_LOG)"), ""]
    card = "\n".join(L)
    combined = len(card.encode("utf-8")) + size(os.path.join(project, "STATUS_REPORT.md"))
    print(card)
    print("presupuesto lectura: %d B  %s" % (combined, "OK (<10 KB)" if combined < 10 * 1024 else "EXCEDIDO"))
    return 0 if combined < 10 * 1024 else 1


def snapshot(project, note):
    project = os.path.abspath(project)
    log = os.path.join(project, "STATUS_LOG.md")
    if not os.path.exists(log):
        print("SNAPSHOT-FAIL: STATUS_LOG.md no existe (ejecuta ensure normal primero)")
        return 1
    line = "- %s | snapshot (P3): %s" % (utc(), note or "sin nota")
    tmp = log + ".tmp"
    try:
        old = open(log, encoding="utf-8").read()
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(line + "\n" + old)
        os.replace(tmp, log)
    except OSError as e:
        print("SNAPSHOT-FAIL: %s" % e)
        return 1
    print("SNAPSHOT: 1 línea añadida al tope de STATUS_LOG.md")
    seed_py = os.path.join(os.path.dirname(os.path.abspath(__file__)), "seed.py")
    if os.path.exists(seed_py):
        r = subprocess.run([sys.executable, seed_py, project, "--apply"], capture_output=True, text=True)
        tail = (r.stdout + r.stderr).splitlines()[-1] if (r.stdout + r.stderr).strip() else ""
        print("CARD: " + (tail or "ok (rc=%d)" % r.returncode))
        return 0 if r.returncode == 0 else 1
    return 0


def recover(project):
    project = os.path.abspath(project)
    sp = os.path.join(project, "skill_state")
    events_path = os.path.join(sp, "events", "events.jsonl")
    try:
        events = [json.loads(l) for l in open(events_path, encoding="utf-8") if l.strip()]
    except (OSError, json.JSONDecodeError) as e:
        events = []
        print("RECOVER: event-log ilegible (%s)" % e)
    ist = load_json(os.path.join(sp, "interop_state.json")) or {}
    interop = ist.get("interop", {})
    zones = ist.get("zones", {})
    L = [
        "== RECOVER — runbook (P3) ==",
        "proyecto: " + project,
        "cuándo:   " + utc(),
        "",
    ]
    not_done = [z for z, v in zones.items() if isinstance(v, dict) and v.get("status") not in (None, "done")]
    L.append("1) Zonas no cerradas: %s" % (", ".join(not_done) or "ninguna (todas done o vacías)"))
    last_sync = interop.get("last_sync", "")
    stale = [e for e in events if e.get("at", "") > (last_sync or "")]
    L.append("2) Eventos posteriores a last_sync (%s): %d" % (last_sync or "?", len(stale)))
    if stale:
        L.append("   -> estado universal posiblemente desactualizado; ensure normal lo reconcilia")
    arts = set()
    adir = os.path.join(sp, "artifacts")
    if os.path.isdir(adir):
        arts = {f[:12] for f in os.listdir(adir)}
    checked = []
    shadow = os.path.join(project, "skills")
    if os.path.isdir(shadow):
        for skill in sorted(os.listdir(shadow)):
            sk = os.path.join(shadow, skill, "SKILL.md")
            if os.path.exists(sk):
                checked.append((skill, (sha(sk) or "")[:12] in arts))
    L.append("3) Store de artefactos: %d ficheros | sombras verificadas: %s" %
             (len(arts), ", ".join("%s=%s" % (s, "ok" if ok else "FALTA") for s, ok in checked) or "ninguna"))
    try:
        head = subprocess.run(["git", "-C", project, "rev-parse", "--short", "HEAD"],
                              capture_output=True, text=True).stdout.strip()
        dirty = subprocess.run(["git", "-C", project, "status", "--porcelain"],
                               capture_output=True, text=True).stdout.strip().splitlines()
    except OSError:
        head, dirty = "?", []
    L.append("4) Git: HEAD %s | cambios sin commitear: %d" % (head or "?", len(dirty)))
    L += [
        "",
        "5) Runbook de reconstrucción (en orden):",
        "   a. ensure.py <proyecto>          -> reconcilia kit/railes/punteros/card",
        "   b. Entry card + tope de STATUS_LOG -> dónde estábamos",
        "   c. git log --oneline -5           -> últimos commits reales",
        "   d. Verificar artefactos (paso 3)  -> restaurar specs desde store si deriva",
        "   e. Re-ejecutar gates del proyecto (verify_anti_catastrophe, tests)",
    ]
    print("\n".join(L))
    return 0


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("entry", "snapshot", "recover"):
        print(__doc__)
        return 2
    cmd, project = sys.argv[1], sys.argv[2]
    if not os.path.isdir(project):
        print("ERROR: proyecto no encontrado:", project)
        return 1
    if cmd == "entry":
        return entry(project)
    if cmd == "snapshot":
        return snapshot(project, " ".join(sys.argv[3:]))
    return recover(project)


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except (AttributeError, OSError):
        pass
    sys.exit(main())
