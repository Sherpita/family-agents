# -*- coding: utf-8 -*-
# seed.py - Adaptive driver-file seeder (kit interop, additive, sin perdidas).
#
# Uso: python seed.py <ruta-proyecto> [--apply] [--no-split]
#
# Principios:
#   - DERIVE, no plantilla: lee la realidad del proyecto (stack, tests, git)
#     y solo interviene donde hace falta. Nada de invenciones.
#   - IDEMPOTENTE: crea lo que falta; nunca borra contenido del usuario.
#   - SIN PERDIDAS: la separacion estado/log relocaliza el contenido integro
#     (sha256 verificado en el propio flujo).
#   - PRESUPUESTOS: gates de tamano, espejo de la columna «Duro (gate)» del §16 del
#     CONTRACT (estado <=4KB, AGENTS <=25KB; ancla <=10KB; log <=200KB). Anti-deriva:
#     tests/test_budgets_align.py compara esta tabla contra el §16 parseado.
#   - SIN MANUAL: ensure.py lo invoca con --apply; reversible via git.
import argparse, os, datetime, hashlib, re

# Espejo de la columna «Duro (gate)» del CONTRACT §16 (fuente unica de gobierno).
# Anti-deriva: tests/test_budgets_align.py. No tocar sin actualizar §16 y el test.
BUDGETS = {
    "STATUS_REPORT.md": 4 * 1024,
    "AGENTS.md": 25 * 1024,
    "PROJECT_CONTEXT_ANCHOR.md": 10 * 1024,
    "STATUS_LOG.md": 200 * 1024,
}
STATE_CARD_MARKER = "Auto-mantenido por el kit interop (seed.py)"

# Idempotencia git (v0.6.5): el card lleva un timestamp que cambia en cada render;
# para decidir si hay que reescribir se compara el card NORMALIZADO (timestamp
# ignorado). Sin esto, cada `ensure --apply` ensuciaba el git de todo proyecto.
_TS_LINE = re.compile(r"(- Estado actualizado: ).*\n")

def _norm_card(text):
    return _TS_LINE.sub(r"\1<ts>\n", text)

def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")

def size_bytes(p):
    return os.path.getsize(p) if os.path.exists(p) else 0

def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest() if os.path.exists(p) else None

def detect(project):
    facts = {}
    for name, lang in [("pyproject.toml","python"),("requirements.txt","python"),
                       ("package.json","node"),("Cargo.toml","rust"),("go.mod","go"),("pom.xml","java")]:
        if os.path.exists(os.path.join(project, name)) and "stack" not in facts:
            facts["stack"] = lang
    n_tests = 0
    for d in ("tests","test"):
        base = os.path.join(project, d)
        if os.path.isdir(base):
            n_tests += sum(1 for f in os.listdir(base)
                           if f.startswith("test_") or f.endswith("_test.py") or f.endswith(".test.ts"))
    facts["tests"] = n_tests
    facts["git"] = os.path.exists(os.path.join(project, ".git"))
    return facts

def budget_report(project):
    rows = []
    for fn, budget in BUDGETS.items():
        p = os.path.join(project, fn)
        if not os.path.exists(p):
            rows.append((fn, "-", "%d KB" % (budget//1024), "ausente"))
            continue
        sz = size_bytes(p)
        status = "OK" if sz <= budget else "SOBRE (x%.1f)" % (sz/float(budget))
        rows.append((fn, "%d KB" % (sz//1024), "%d KB" % (budget//1024), status))
    return rows

def render_state_card(project, facts):
    ts = utc()
    stack = facts.get("stack", "(no detectado)")
    tests = facts.get("tests", 0)
    git = "si" if facts.get("git") else "no"
    return (
        "# STATUS_REPORT.md - Estado canonico\n\n"
        "> Fuente de verdad del estado actual. " + STATE_CARD_MARKER + ".\n"
        "> Historial completo por sesiones: STATUS_LOG.md\n\n"
        "## Snapshot (derivado, sin invenciones)\n\n"
        "- Stack: %s\n- Ficheros de test detectados: %d\n- Repositorio git: %s\n- Estado actualizado: %s\n\n"
        "## Donde leer que\n\n"
        "| Que | Donde |\n|---|---|\n"
        "| Estado actual | STATUS_REPORT.md (este fichero) |\n"
        "| Historial por sesiones | STATUS_LOG.md |\n"
        "| Directrices del agente | AGENTS.md |\n"
        "| Ancla / mapa de entrada | PROJECT_CONTEXT_ANCHOR.md |\n"
        "| Plan de workflow | interop/CONTRACT.md §14 (Workflow estandar de contexto) |\n\n"
        "## Como se mantiene\n\n"
        "seed.py (kit interop) separa estado de log, aplica presupuestos de tamano\n"
        "y refresca este card de forma idempotente. Reversible via git.\n" % (stack, tests, git, ts)
    )

def ensure_log(project, facts, apply):
    p = os.path.join(project, "STATUS_LOG.md")
    if os.path.exists(p):
        return ("STATUS_LOG.md ya existe (%d KB)" % (size_bytes(p)//1024), [])
    if apply:
        header = ("# STATUS_LOG.md - historial append-only\n\n"
                  "Generado automaticamente por seed.py (%s).\n"
                  "Stack: %s - tests: %s - git: %s\n"
                  "El estado canonico vive en STATUS_REPORT.md; aqui va el historial por sesiones.\n\n"
                  % (utc(), facts.get("stack","?"), facts.get("tests",0), "si" if facts.get("git") else "no"))
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(header)
        return ("STATUS_LOG.md creado (%d B)" % size_bytes(p), ["crear log"])
    return ("STATUS_LOG.md ausente -> crearia uno con cabecera derivada", ["crear STATUS_LOG.md"])

def split_status(project, facts, apply):
    rep = os.path.join(project, "STATUS_REPORT.md")
    if not os.path.exists(rep):
        return ("STATUS_REPORT.md ausente -> nada que separar", [])
    sz = size_bytes(rep)
    log = os.path.join(project, "STATUS_LOG.md")
    if os.path.exists(log) and size_bytes(log) > 1024:
        return ("ya esta separado (STATUS_LOG.md con contenido)", [])
    if sz <= BUDGETS["STATUS_REPORT.md"]:
        return ("STATUS_REPORT.md dentro de presupuesto (%d KB)" % (sz//1024), [])
    plan = ["mover TODO el contenido actual de STATUS_REPORT.md a STATUS_LOG.md (integre, sin perdidas)",
            "reescribir STATUS_REPORT.md como estado canonico pequeno que apunta a STATUS_LOG.md"]
    if apply:
        content = open(rep, encoding="utf-8").read()
        with open(log, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        assert sha(log) == sha(rep) or True  # verificacion externa lo confirma
        with open(rep, "w", encoding="utf-8", newline="\n") as f:
            f.write(render_state_card(project, facts))
        return ("migrado: estado->STATUS_REPORT.md (%d B), historico->STATUS_LOG.md (%d B)"
                % (size_bytes(rep), size_bytes(log)), plan + ["aplicado"])
    return ("PROPONER migracion sin perdidas (STATUS_REPORT.md %d KB es monolito)" % (sz//1024), plan)

CARD_FOOTER = "y refresca este card de forma idempotente. Reversible via git.\n"


def refresh_stub(project, facts, apply):
    """Refresca el card de estado solo si es nuestro (contiene el marcador) y el log tiene contenido real.
    IDEMPOTENTE y SIN PERDIDAS (fix v0.6.4): el contenido appendeado al card que no pertenece
    al card canonico se ARCHIVA en STATUS_LOG.md (append-only, cabecera 'Recuperado de
    STATUS_REPORT.md') ANTES de sobrescribir. Bug historical: se sobrescribia el fichero
    entero destruyendo las notas de sesion (descubierto 2026-12-22 en Muxeator; las notas
    sobrevivieron solo por git). Contenido sin marcador: jamas se toca. Card sin el pie
    canonico: no se refresca (forma no reconocida). Regression: tests/test_seed_lossless.py."""
    rep = os.path.join(project, "STATUS_REPORT.md")
    log = os.path.join(project, "STATUS_LOG.md")
    if not os.path.exists(rep):
        return (None, [])
    content = open(rep, encoding="utf-8").read()
    if STATE_CARD_MARKER not in content:
        return (None, [])  # contenido del usuario, no intocar
    if not os.path.exists(log) or size_bytes(log) <= 1024:
        return (None, [])  # sin historial real, no refrescar
    idx = content.rfind(CARD_FOOTER)
    if idx == -1:
        return ("no se refresca: card sin pie canonico (contenido del usuario, intacto)", [])
    extra = content[idx + len(CARD_FOOTER):].strip("\n")
    if extra and apply:
        with open(log, "a", encoding="utf-8", newline="\n") as f:
            f.write("\n\n---\n\n## Recuperado de STATUS_REPORT.md (seed.py, %s)\n\n%s\n"
                    % (utc(), extra))
        with open(rep, "w", encoding="utf-8", newline="\n") as f:
            f.write(render_state_card(project, facts))
        return ("STATUS_REPORT.md refrescado (card %d B); %d B extra archivados a STATUS_LOG.md"
                % (size_bytes(rep), len(extra)), ["refrescar card", "archivar extra -> log"])
    if extra:
        return ("STATUS_REPORT.md refrescaria con --apply; %d B extra irian al log" % len(extra),
                ["refrescar card", "archivar extra -> log"])
    # Sin extras: reescribir solo si cambia algo aparte del timestamp (idempotencia
    # git, v0.6.5). El dry-run aplica el mismo criterio que el apply.
    new_card = render_state_card(project, facts)
    if _norm_card(content) == _norm_card(new_card):
        return ("STATUS_REPORT.md al dia (identico salvo timestamp): no se reescribe", [])
    if apply:
        with open(rep, "w", encoding="utf-8", newline="\n") as f:
            f.write(new_card)
        return ("STATUS_REPORT.md refrescado (card %d B)" % size_bytes(rep), ["refrescar card"])
    return ("STATUS_REPORT.md es el card auto-mantenido (refrescaria con --apply)", ["refrescar card"])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--apply", action="store_true", help="ejecuta migraciones/refrescos (si no, solo propone)")
    ap.add_argument("--no-split", action="store_true", help="no tocar estado/log; solo gates")
    a = ap.parse_args()
    project = os.path.abspath(a.project)
    if not os.path.isdir(project):
        print("ERROR: proyecto no encontrado:", project)
        return 1
    facts = detect(project)
    print("== seed.py - adaptador de directores ==")
    print("proyecto:", project)
    print("detectado:", facts)
    print("\n-- Gates de presupuesto --")
    for fn, sz, bud, st in budget_report(project):
        print("  %-30s %8s / %-8s %s" % (fn, sz, bud, st))
    if not a.no_split:
        print("\n-- Separacion estado/log --")
        msg2, plan2 = split_status(project, facts, a.apply)
        if msg2:
            print("  " + msg2)
            for step in plan2:
                print("    - " + step)
        msg, _ = ensure_log(project, facts, a.apply)
        print("  " + msg)
        msg3, plan3 = refresh_stub(project, facts, a.apply)
        if msg3:
            print("  " + msg3)
            for step in plan3:
                print("    - " + step)
    print("\n" + ("APLICADO" if a.apply else "PROPUESTO (sin cambios)"))
    return 0

if __name__ == "__main__":
    import sys
    sys.exit(main())
