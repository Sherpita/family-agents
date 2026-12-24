#!/usr/bin/env python
"""agentsmd.py — lifecycle de AGENTS.md (kit interop; versión viva: CONTRACT.md).

Auto-adaptación (idea cont. 14, 2026-12-22): la plantilla se renderiza con
hechos deterministas del proyecto (layout/gates/stack via detect_facts) y la
versión viva del contrato — propuesta reproducible, sin placeholders huérfanos.

scan <project>:  cobertura de AGENTS.md contra el esquema + ineficiencias.
ensure <project> [--apply]:
  - sin AGENTS.md y sin --apply  -> escribe propuesta.
  - sin AGENTS.md y con --apply  -> crea desde plantilla Muxeator.
  - con AGENTS.md                -> propone secciones nuevas (nunca reescribe);
                                    aplica solo con --apply Y previa aprobacion
                                    del usuario (--approve). Validacion obligatoria.
"""
import argparse, hashlib, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from contract import atomic_write, contract_version

def _strip_meta_note(text):
    """Quita bloques meta de propuesta ("Propuesta pendiente") antes de
    volcar el contenido aprobado en AGENTS.md. Defensivo contra propuestas
    generadas por versiones antiguas que incrustaban notas de proceso."""
    return re.sub(r"\n\n---\s*\n\n## Propuesta pendiente de validaci[o\u00f3]n del usuario.*?\Z", "", text, flags=re.DOTALL).rstrip() + "\n"

REQUIRED = [
    ("House rules", r"## 1"),
    ("Layout del repositorio", r"## 2"),
    ("Never destroy", r"## 3"),
    ("Gates de calidad", r"## 5"),
    ("Convenciones de código", r"## 7"),
    ("Sistema de agentes", r"## 8"),
    ("Interoperabilidad de skills", r"## 9"),
    ("Registro de ideas fuera de alcance", r"## 10"),
]

NEW_SECTIONS = """## 9. Interoperabilidad de skills

- Contrato canónico: `~/.agents/interop\\CONTRACT.md` (v{{CONTRACT_VERSION}}).
- Antes de cualquier trabajo de orquestación: `python ~/.agents/interop\\ensure.py <ruta-del-proyecto>`.
- Higiene del espacio de trabajo: `ensure.py` cuarentena automáticamente la basura antigua; audita con `hygiene.py report <proyecto>`; config por proyecto en `hygiene.json`.
- Estado compartido: `skill_state/interop_state.json` (schema universal-state/2.2; log append-only en `skill_state/events/`).
- Gate SOC reproducible antes de cada handoff con evidencia.
- Los ficheros railes del proyecto (Project Rails Base v1.0.0, en `interop/rails/`)
  se auditan y despliegan AUTOMATICAMENTE si faltan, estan parciales o corruptos
  (`ensure.py` los incluye por defecto; opt-out: `--no-rails`). No se crean a mano
  salvo que el usuario pida una version propia de un fichero.

## 10. Registro de ideas fuera de alcance

- Ideas detectadas que NO entran en el trabajo actual se registran aquí (no en memoria de sesión) y se revisan en el siguiente sprint.
"""

TEMPLATE = """# Reglas del proyecto — {{NOMBRE_PROYECTO}}

> Esquema base adaptado del AGENTS.md de Muxeator. Valídalo y adáptalo.

## 1. House rules (adaptables)

- Nunca reescribir archivos existente sin propuesta del usuario.
- Cada cambio de este fichero debe proponerse y validarse (ver §11 de CONTRACT).

## 2. Este repositorio

{{LAYOUT}}
{{STACK}}
- A qué va cada cambio (feature, fix, chore, docs).

## 3. Never destroy

- No borrar datos de usuario, artefactos ni historial de sesión.
- Las migraciones son aditivas; los LEGACY se congelan, no se eliminan.

## 4. Assets

- Lista los recursos críticos (modelos, fixtures, documentos) y cómo se regeneran.

## 5. Puertas de calidad antes de cada commit

{{GATES}}

## 6. Limpieza de sala (clean room)

- Qué se puede borrar, qué es intocable, qué se archiva.

## 7. Convenciones del código

- Estilos, nomenclatura, organización de módulos, comentarios y tests.

## 8. Sistema de agentes

- Skills disponibles, cuándo se activan, y su flujo de handoffs.

""" + NEW_SECTIONS

SKIP_FACTS = {".git", "__pycache__", "node_modules", ".venv", "venv", "dist", "build",
              ".tox", ".mypy_cache", ".pytest_cache", ".ruff_cache", ".idea", ".vscode",
              "archive", "quarantine", "skill_state", ".agents"}


def detect_facts(project):
    """Hechos deterministas del proyecto para auto-adaptar la plantilla (idea
    cont. 14, 2026-12-22). Solo lectura; topes estrictos (§21 mínimos de
    directorio — anti-hinchazón). Devuelve {"stack": [], "gates": [], "layout": []}."""
    facts = {"stack": [], "gates": [], "layout": []}
    try:
        entries = sorted(os.listdir(project))
    except OSError:
        return facts
    dirs = [e + "/" for e in entries
              if not e.startswith(".") and e not in SKIP_FACTS
              and os.path.isdir(os.path.join(project, e))]
    facts["layout"] = dirs[:12]

    def _read(name, cap=300_000):
        p = os.path.join(project, name)
        try:
            if os.path.isfile(p) and os.path.getsize(p) <= cap:
                with open(p, encoding="utf-8", errors="replace") as f:
                    return f.read()
        except OSError:
            pass
        return ""

    pyproject = _read("pyproject.toml")
    pkg_raw = _read("package.json")
    makefile = _read("Makefile")
    gates = []
    if ("[tool.pytest" in pyproject
            or os.path.exists(os.path.join(project, "pytest.ini"))
            or os.path.exists(os.path.join(project, "tox.ini"))
            or "tests" in dirs):
        gates.append("pytest -q")
    if ("[tool.ruff" in pyproject
            or os.path.exists(os.path.join(project, "ruff.toml"))
            or os.path.exists(os.path.join(project, ".ruff.toml"))):
        gates.append("ruff check .")
    if "[tool.mypy" in pyproject or os.path.exists(os.path.join(project, "mypy.ini")):
        gates.append("mypy .")
    if pkg_raw:
        try:
            scripts = json.loads(pkg_raw).get("scripts", {}) or {}
        except ValueError:
            scripts = {}
        if os.path.exists(os.path.join(project, "pnpm-lock.yaml")):
            pm = "pnpm"
        elif os.path.exists(os.path.join(project, "yarn.lock")):
            pm = "yarn"
        else:
            pm = "npm"
        if "test" in scripts:
            gates.append(pm + " test")
        if "lint" in scripts:
            gates.append(pm + " lint" if pm != "npm" else "npm run lint")
        if "build" in scripts:
            gates.append(pm + " build" if pm != "npm" else "npm run build")
    for target in ("test", "lint", "build"):
        if re.search(r"^" + target + r":", makefile, re.M):
            gates.append("make " + target)
    if os.path.exists(os.path.join(project, "Cargo.toml")):
        gates.append("cargo test")
    if os.path.exists(os.path.join(project, "go.mod")):
        gates.append("go test ./...")
    facts["gates"] = gates[:6]

    stack = []
    if pyproject or _read("requirements.txt") or any(e.endswith(".py") for e in entries):
        stack.append("Python")
    if pkg_raw:
        stack.append("Node.js")
    if os.path.exists(os.path.join(project, "Cargo.toml")):
        stack.append("Rust")
    if os.path.exists(os.path.join(project, "go.mod")):
        stack.append("Go")
    if (os.path.exists(os.path.join(project, "pom.xml"))
            or any(os.path.exists(os.path.join(project, f))
                   for f in ("build.gradle", "build.gradle.kts"))):
        stack.append("JVM")
    if makefile:
        stack.append("make")
    facts["stack"] = stack[:5]
    return facts


def render_template(project):
    """Plantilla auto-adaptada (idea cont. 14): hechos deterministas del proyecto
    + versión viva del contrato. Sin timestamps → determinista (la propuesta es
    reproducible y aprobable byte a byte)."""
    f = detect_facts(project)
    name = os.path.basename(os.path.abspath(project)) or "proyecto"
    layout = ("- Estructura verificada (auto-detectada): " + ", ".join("`" + d + "`" for d in f["layout"]) + "."
              if f["layout"] else "- Describe el layout: qué carpeta es qué, dónde vive el código.")
    stack = ("- Stack (auto-detectado, verifícalo): " + ", ".join(f["stack"]) + "."
             if f["stack"] else "- Stack: (completa a mano).")
    gates = ("- Detectados (verifícalos antes de confiar): " + ", ".join("`" + g + "`" for g in f["gates"]) + "."
             if f["gates"] else "- Comandos exactos de build/test/lint que DEBEN pasar antes de commit.")
    t = TEMPLATE.replace("{{NOMBRE_PROYECTO}}", name)
    t = t.replace("{{LAYOUT}}", layout).replace("{{STACK}}", stack).replace("{{GATES}}", gates)
    return t.replace("{{CONTRACT_VERSION}}", contract_version())


def scan(project):
    p = os.path.join(project, "AGENTS.md")
    if not os.path.exists(p):
        return {"exists": False, "missing": [n for n, _ in REQUIRED],
                "inefficiencies": ["AGENTS.md ausente: crear con ensure --apply"]}
    t = open(p, encoding="utf-8").read()
    missing = [n for n, pat in REQUIRED if not re.search(pat, t)]
    ineff = []
    if "CONTRACT" not in t:
        ineff.append("sin referencia al contrato de interoperabilidad")
    if not re.search(r"\b(pnpm|npm|node|python|pytest|vitest|playwright|mvn|cargo)\b", t, re.I):
        ineff.append("sin comandos de build/test documentados")
    if "7a238ea5" in t:
        ineff.append("puntero de contrato obsoleto (v2.0)")
    if "08eede75" in t:
        ineff.append("puntero de contrato obsoleto (v2.1)")
    if len(missing) > 3:
        ineff.append("esquema muy divergente del base: revisar con ensure")
    return {"exists": True, "missing": missing, "inefficiencies": ineff}

def _proposed_ok(project):
    """True si la propuesta pendiente fue aprobada por el usuario (--approve)."""
    prop = os.path.join(project, ".agents", "proposals", "AGENTS.md.proposed")
    if not os.path.exists(prop):
        return False
    af = os.path.join(project, ".agents", "proposals", "AGENTS.md.approved")
    if not os.path.exists(af):
        return False
    try:
        sha = hashlib.sha256(open(prop, "rb").read()).hexdigest()
        return open(af, encoding="utf-8").read().strip().endswith(sha)
    except Exception:
        return False


def approve(project):
    """Marca la propuesta pendiente como aprobada (validacion del usuario)."""
    prop = os.path.join(project, ".agents", "proposals", "AGENTS.md.proposed")
    if not os.path.exists(prop):
        return "NO-PROPOSAL", "no hay propuesta pendiente; ejecuta ensure primero"
    sha = hashlib.sha256(open(prop, "rb").read()).hexdigest()
    af = os.path.join(project, ".agents", "proposals", "AGENTS.md.approved")
    atomic_write(af, "AGENTS.md.approved %s\n%s\n" % (time.strftime("%Y-%m-%dT%H:%M:%S"), sha))
    return "APPROVED", prop


def ensure(project, apply=False):
    r = scan(project)
    p = os.path.join(project, "AGENTS.md")
    prop = os.path.join(project, ".agents", "proposals", "AGENTS.md.proposed")
    if not r["exists"]:
        if apply:
            if not _proposed_ok(project):
                return "BLOCKED", ["propuesta sin aprobar"], ["ejecuta: agentsmd.py --approve <proyecto> antes de --apply"]
            atomic_write(p, render_template(project))
            return "DEPLOY", ["AGENTS.md creado desde plantilla auto-adaptada"], []
        atomic_write(prop, render_template(project))
        return "PROPOSE", [prop], r["inefficiencies"]
    if r["missing"]:
        current = open(p, encoding="utf-8").read()
        extra = "\n" + NEW_SECTIONS.replace("{{CONTRACT_VERSION}}", contract_version()) if not any(s in current for s in ("## 9", "## 10")) else ""
        if apply:
            if not _proposed_ok(project):
                return "BLOCKED", ["propuesta sin aprobar"], ["ejecuta: agentsmd.py --approve <proyecto> antes de --apply"]
            # --apply escribe EXACTAMENTE lo aprobado (la propuesta es determinista: sin nota dinámica).
            if os.path.exists(prop):
                atomic_write(p, _strip_meta_note(open(prop, encoding="utf-8").read()))
            else:
                atomic_write(p, current + extra)
            return "APPLY", ["secciones nuevas en AGENTS.md (contenido aprobado)"], r["inefficiencies"]
        atomic_write(prop, current + extra)
        return "PROPOSE", [prop], r["inefficiencies"] + ["faltan: " + ", ".join(r["missing"])]
    return "NO-CHANGE", [], r["inefficiencies"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project", nargs="?")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--approve", action="store_true", help="validar la propuesta pendiente")
    a = ap.parse_args()
    project = a.project or os.getcwd()
    if len(sys.argv) > 1 and sys.argv[1] == "scan":
        import json
        print(json.dumps(scan(project), ensure_ascii=False, indent=2))
        return
    if a.approve:
        action, detail = approve(project)
        print("approve:", action)
        print("  -", detail)
        return
    action, detail, ineff = ensure(project, a.apply)
    print("ensure:", action)
    for d in detail:
        print("  -", d)
    for e in ineff:
        print("  [ineficiencia]", e)
    if action == "PROPOSE":
        print("Pendiente de decisión del usuario: revisar la propuesta antes de aplicar.")
    if action == "BLOCKED":
        print("Bloqueado: la propuesta debe ser aprobada por el usuario (--approve) antes de --apply.")


if __name__ == "__main__":
    main()
