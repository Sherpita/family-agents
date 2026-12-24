# -*- coding: utf-8 -*-
"""Patch interop kit to v2.1: CONTRACT sections, agentsmd.py, ensure.py.
Run once from the sandbox: python tools_patch.py"""
import os, re, hashlib, io

INTEROP = r"~/.agents/interop"

def rd(p):
    with open(p, encoding="utf-8") as f:
        return f.read()

def wr(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(s)

def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()

# ---- 1. CONTRACT.md: append sections 11 & 12, bump version ------------
c = rd(os.path.join(INTEROP, "CONTRACT.md"))
anchor = '## 10. Files'
assert anchor in c, "anchor not found"
new_sections = r"""

## 11. Política AGENTS.md (v2.1)

`AGENTS.md` es el contrato operativo del proyecto con los agentes. El kit lo gestiona como artefacto de primera clase:

- **11.1 Esquema base.** La referencia de esquema es el `AGENTS.md` de Muxeator (house rules, layout del repo, never-destroy, gates de calidad, clean room, convenciones de código, sistema de agentes). Nuevos proyectos lo reciben adaptado vía `agentsmd.py`.
- **11.2 Detección de ineficiencias.** `agentsmd.py scan <project>` evalúa: secciones requeridas ausentes, puntero de contrato obsoleto, ausencia de comandos de build/test, y registros de ideas fuera de alcance (que deben vivir en AGENTS.md, no solo en memoria de la sesión).
- **11.3 Creación y ampliación dinámicas.** `agentsmd.py ensure <project>` crea el fichero desde plantilla si falta; si existe, SOLO propone secciones nuevas. Nunca reescribe ni borra contenido existente. Las propuestas se depositan en `.agents/proposals\AGENTS.md.proposed`.
- **11.4 Validación del usuario.** Todo cambio en `AGENTS.md` es propuesta, nunca aplicación automática. El usuario aprueba o rechaza; solo la aprobación dispara la aplicación. `--apply` explícito es obligatorio para escribir.
- **11.5 Crecimiento con el proyecto.** Las skills proponen adiciones conforme aprenden del proyecto (nuevos gates, comandos, reglas), vía 11.3.

## 12. Despliegue automático (v2.1)

- **12.1 Punto único de entrada.** Las skills invocan `python ~/.agents/interop\ensure.py <project>` antes de cualquier trabajo de interoperabilidad. No invocan `install.py`/`verify.py` por separado.
- **12.2 Semántica.** `ensure.py` ejecuta: verify → si falta el kit, está parcial (ficheros requeridos ausentes) o el puntero está corrupto → repara/re-instala idempotente sin destruir datos → `agentsmd.py ensure` (propuesta si el proyecto ya tiene AGENTS.md) → re-verify.
- **12.3 Notificación obligatoria.** `ensure.py` imprime siempre un resumen con la acción (`DEPLOY` / `REPAIR` / `NO-CHANGE`), lo creado/reparado, y lo pendiente de decisión del usuario (p.ej. propuesta de AGENTS.md).
- **12.4 Idempotencia.** Re-ejecutar `ensure.py` sobre un proyecto sano produce `NO-CHANGE` sin tocar nada.
"""
c = c.rstrip() + new_sections
head = c[:600]
c = re.sub(r"2\.0\.0", "2.1.0", head) + c[600:]
wr(os.path.join(INTEROP, "CONTRACT.md"), c)
new_contract_hash = sha(c)
print("CONTRACT v2.1 written; sha256 =", new_contract_hash)

# ---- 2. agentsmd.py ----------------------------------------------------
AGENTSMD = r'''#!/usr/bin/env python
"""agentsmd.py — lifecycle de AGENTS.md (interop kit v2.1).

scan <project>:  cobertura de AGENTS.md contra el esquema + ineficiencias.
ensure <project> [--apply]:
  - sin AGENTS.md y sin --apply  -> escribe propuesta.
  - sin AGENTS.md y con --apply  -> crea desde plantilla Muxeator.
  - con AGENTS.md                -> propone secciones nuevas (nunca reescribe);
                                    aplica solo con --apply.
"""
import argparse, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from contract import atomic_write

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

- Contrato canónico: `~/.agents/interop\\CONTRACT.md` (v2.1.0).
- Antes de cualquier trabajo de orquestación: `python ~/.agents/interop\\ensure.py <ruta-del-proyecto>`.
- Estado compartido: `.agents/interop/state/universal-state.json` (schema universal-state/2.1).
- Gate SOC reproducible antes de cada handoff con evidencia.

## 10. Registro de ideas fuera de alcance

- Ideas detectadas que NO entran en el trabajo actual se registran aquí (no en memoria de sesión) y se revisan en el siguiente sprint.
"""

TEMPLATE = """# Reglas del proyecto — {{NOMBRE_PROYECTO}}

> Esquema base adaptado del AGENTS.md de Muxeator. Valídalo y adáptalo.

## 1. House rules (adaptables)

- Nunca reescribir archivos existente sin propuesta del usuario.
- Cada cambio de este fichero debe proponerse y validarse (ver §10... no, ver 11 de CONTRACT).

## 2. Este repositorio

- Describe el layout: qué carpeta es qué, dónde vive el código.
- A qué va cada cambio (feature, fix, chore, docs).

## 3. Never destroy

- No borrar datos de usuario, artefactos ni historial de sesión.
- Las migraciones son aditivas; los LEGACY se congelan, no se eliminan.

## 4. Assets

- Lista los recursos críticos (modelos, fixtures, documentos) y cómo se regeneran.

## 5. Puertas de calidad antes de cada commit

- Comandos exactos de build/test/lint que DEBEN pasar antes de commit.

## 6. Limpieza de sala (clean room)

- Qué se puede borrar, qué es intocable, qué se archiva.

## 7. Convenciones del código

- Estilos, nomenclatura, organización de módulos, comentarios y tests.

## 8. Sistema de agentes

- Skills disponibles, cuándo se activan, y su flujo de handoffs.

""" + NEW_SECTIONS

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
    if len(missing) > 3:
        ineff.append("esquema muy divergente del base: revisar con ensure")
    return {"exists": True, "missing": missing, "inefficiencies": ineff}

def ensure(project, apply=False):
    r = scan(project)
    p = os.path.join(project, "AGENTS.md")
    prop = os.path.join(project, ".agents", "proposals", "AGENTS.md.proposed")
    if not r["exists"]:
        if apply:
            atomic_write(p, TEMPLATE.replace("{{NOMBRE_PROYECTO}}", os.path.basename(project) or "proyecto"))
            return "DEPLOY", ["AGENTS.md creado desde plantilla (Muxeator)"], []
        atomic_write(prop, TEMPLATE)
        return "PROPOSE", [prop], r["inefficiencies"]
    if r["missing"]:
        current = open(p, encoding="utf-8").read()
        extra = "\n" + NEW_SECTIONS if not any(s in current for s in ("## 9", "## 10")) else ""
        note = "\n\n---\n\n## Propuesta pendiente de validación del usuario\n\nSecciones nuevas propuestas: %s.\n" % ", ".join(r["missing"])
        atomic_write(prop, current + extra + note)
        if apply:
            atomic_write(p, current + extra)
            return "APPLY", ["secciones añadidas a AGENTS.md"], r["inefficiencies"]
        return "PROPOSE", [prop], r["inefficiencies"] + ["faltan: " + ", ".join(r["missing"])]
    return "NO-CHANGE", [], r["inefficiencies"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project", nargs="?")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    project = a.project or os.getcwd()
    if len(sys.argv) > 1 and sys.argv[1] == "scan":
        import json
        print(json.dumps(scan(project), ensure_ascii=False, indent=2))
        return
    action, detail, ineff = ensure(project, a.apply)
    print("ensure:", action)
    for d in detail:
        print("  -", d)
    for e in ineff:
        print("  [ineficiencia]", e)
    if action == "PROPOSE":
        print("Pendiente de decisión del usuario: revisar la propuesta antes de aplicar.")


if __name__ == "__main__":
    main()
'''
wr(os.path.join(INTEROP, "agentsmd.py"), AGENTSMD)
print("agentsmd.py written")

# ---- 3. ensure.py ------------------------------------------------------
ENSURE = r'''#!/usr/bin/env python
"""ensure.py — despliegue automático del kit (CONTRACT v2.1 §12).

Uso: python ensure.py <ruta-del-proyecto>
verify -> repara si falta/parcial/corrupto -> agentsmd ensure (propuesta) -> resumen.
"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
REQUIRED_KIT = ["CONTRACT.md", "contract.py", "install.py", "verify.py", "schema.universal-state.v2.1.json"]

def run(py, *args):
    r = subprocess.run([sys.executable, py, *args], capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()

def main():
    project = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
    actions, pending = [], []
    rc, out = run(os.path.join(ROOT, "verify.py"), project)
    if rc != 0 or not os.path.exists(os.path.join(project, ".agents", "interop", "CONTRACT.md")):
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
    print("OK" if not any("FAIL" in a for a in actions) else "ERROR")


if __name__ == "__main__":
    main()
'''
wr(os.path.join(INTEROP, "ensure.py"), ENSURE)
print("ensure.py written")

# ---- 4. Update SKILL.md pointer blocks ---------------------------------
for sk in ["buscatron-research", "mipa", "software-qa-guard", "ui-ux-pro-max"]:
    sp = os.path.join(r"~/.agents/skills", sk, "SKILL.md")
    if os.path.exists(sp):
        t = rd(sp)
        if "7a238ea5" in t:
            t = t.replace("7a238ea5a996cf93...", new_contract_hash[:16])
        if "ensure.py" not in t:
            t = t.replace("Verificar: `python ~/.agents/interop\\verify.py --project <ruta>`",
                           "Verificar: `python ~/.agents/interop\\verify.py --project <ruta>`\n- Despliegue automático (recomendado antes de cualquier trabajo de orquestación): `python ~/.agents/interop\\ensure.py <ruta>` (CONTRACT v2.1 §12).")
        wr(sp, t)
        print("pointer updated:", sk)

print("patch done")
