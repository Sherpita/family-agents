#!/usr/bin/env python
"""skill_audit.py - meta-auditoria de skills (dogfooding, read-only).

Audita cada skill contra SUS PROPIAS especificaciones y contra el contrato
de interoperabilidad. Determinista, offline, de solo lectura.
Hallazgos con ids FQ-#### (estilo finding registry de software-qa-guard).

Uso: python skill_audit.py [root] [--root <ruta>] [--only a,b] [--json] [--report <md>]
"""
import argparse, ast, io, json, os, re, subprocess, sys, time
from datetime import datetime, timezone

KIT = os.path.dirname(os.path.abspath(__file__))
DEFAULT_ROOT = os.path.join(os.path.dirname(KIT), "skills")
PATH_PAT = re.compile(r"`([A-Za-z0-9_.\-/\\ ]+?\.(?:py|md|json|txt|css|ts|tsx|rs))`")
ROOT_PAT = re.compile(r"`(tests|references|mipa|qa|docs|interop|buscatron)/[A-Za-z0-9_.\-/\\ ]*?`")
SKIP = {".git", "__pycache__", ".pytest_cache", "node_modules", "dist", "build", ".unsloth-packages"}
CODE_PAT = re.compile(r"\b(TODO|FIXME|HACK)\b|\bmock\b|raise NotImplementedError", re.I)


def sha256(p):
    import hashlib
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()


def skill_md_text(p):
    try:
        return io.open(p, encoding="utf-8").read()
    except UnicodeDecodeError:
        return io.open(p, encoding="utf-8", errors="replace").read()


def code_scan(root):
    """(issues, todos_py, core_py): mock/stub/TODO en codigo no-test."""
    issues, todos, core = [], [], []
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for f in files:
            if not f.endswith(".py"):
                continue
            p = os.path.join(base, f)
            rel = os.path.relpath(p, root).replace("\\", "/")
            todos.append(p)
            if "tests" in rel.split("/"):
                continue
            core.append(p)
            try:
                t = io.open(p, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            for m in CODE_PAT.finditer(t):
                line = t[: m.start()].count("\n") + 1
                tok = m.group(0).lower()
                if tok.startswith("notimplementederror"):
                    issues.append((p, line, "NotImplementedError", 2))
                elif "mock" in tok:
                    issues.append((p, line, "mencion 'mock' en codigo no-test", 1))
                else:
                    issues.append((p, line, tok, 1))
            try:
                tree = ast.parse(t)
            except SyntaxError:
                issues.append((p, 0, "SyntaxError", 3))
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef) and node.name not in ("__init__", "__str__"):
                    abs_dec = set()
                    for d in node.decorator_list:
                        if isinstance(d, ast.Name):
                            abs_dec.add(d.id)
                        elif isinstance(d, ast.Attribute):
                            abs_dec.add(d.attr)
                        elif isinstance(d, ast.Call) and isinstance(d.func, ast.Name):
                            abs_dec.add(d.func.id)
                    if "abstractmethod" in abs_dec:
                        continue
                    body = [s for s in node.body
                            if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))]
                    if not body:
                        issues.append((p, node.lineno, "cuerpo vacio en " + node.name, 1))
                    elif isinstance(body[0], ast.Pass):
                        issues.append((p, node.lineno, "pass en " + node.name, 1))
                    elif (isinstance(body[0], ast.Return) and isinstance(body[0].value, ast.Constant)
                          and body[0].value.value in (None, [], {}) and len(body) == 1):
                        issues.append((p, node.lineno, "return vacio en " + node.name, 1))
    return issues, todos, core


def run_pytest(tests_dir):
    if not os.path.isdir(tests_dir):
        return None, None, "tests/ ausente"
    t0 = time.time()
    try:
        r = subprocess.run([sys.executable, "-m", "pytest", tests_dir, "-q", "--tb=no"],
                           capture_output=True, text=True, timeout=300, cwd=tests_dir)
        m = re.search(r"(\d+)\s+passed", r.stdout)
        n = int(m.group(1)) if m else 0
        return r.returncode, n, f"{r.returncode} rc, {n} passed, {time.time()-t0:.1f}s"
    except subprocess.TimeoutExpired:
        return None, None, "timeout 300s"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root_pos", nargs="?")
    ap.add_argument("--root")
    ap.add_argument("--only")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--report")
    a = ap.parse_args()
    root = os.path.abspath(a.root or a.root_pos or DEFAULT_ROOT)
    if not os.path.isdir(root):
        print("ERROR: root no existe:", root)
        return 2
    only = set(s.strip() for s in (a.only or "").split(",")) if a.only else None
    canon = os.path.join(KIT, "CONTRACT.md")
    canon_text = skill_md_text(canon)
    # v0.6.4 (Tier 1): extracción robusta — la línea 0 era dependencia frágil
    # (si el título del CONTRACT se movía, la auditoría crasheaba con AttributeError).
    canon_ver = None
    for _l in canon_text.splitlines()[:5]:
        _m = re.search(r"v(\d+\.\d+\.\d+)", _l)
        if _m:
            canon_ver = _m.group(1)
            break
    canon_sha = sha256(canon)
    skills = sorted(d for d in os.listdir(root)
                    if os.path.isfile(os.path.join(root, d, "SKILL.md")) and (not only or d in only))
    tmp_names = [s for s in skills if s.startswith("tmp-")]
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    findings = []
    def add(skill, area, summary, sev, repro):
        findings.append({"id": f"FQ-{len(findings)+1:04d}", "skill": skill, "area": area,
                         "summary": summary, "repro": repro, "severity": sev})
    if canon_ver is None:
        add("_kit", "interop", "CONTRACT.md sin vX.Y.Z en sus primeras líneas — punteros de versión no verificables", 2,
            "python skill_audit.py")
    for name in skills:
        sroot = os.path.join(root, name)
        smd = skill_md_text(os.path.join(sroot, "SKILL.md"))
        # Pin de versión unificado (v0.6.4): exige prefijo 'v' + límite de dígito
        # (el substring plano aceptaba p.ej. "12.7.3" esperando "2.7.3").
        # El SHA256 mantiene el chequeo por prefijo canónico de 16 chars.
        if canon_ver is not None and not re.search(r"v" + re.escape(canon_ver) + r"(?!\d)", smd):
            add(name, "interop", f"puntero de contrato desactualizado (espera v{canon_ver})", 2,
                f"python skill_audit.py --only {name}")
        if canon_sha[:16] not in smd:
            add(name, "interop", "SHA256 del contrato en SKILL.md no coincide con el canonico", 2,
                f"python skill_audit.py --only {name}")
        declared = set()
        for m in PATH_PAT.finditer(smd):
            tok = m.group(1)
            if ":" in tok or tok.startswith("C:") or tok.startswith("python "):
                continue
            declared.add(tok)
        for m in ROOT_PAT.finditer(smd):
            tok = m.group(0).strip("`")
            if tok.startswith("python "):
                continue
            declared.add(tok)
        SKIP_REQUIRED = {"universal_state.json", "interop_state.json", "shared_contract.md",
                         "AGENTS.md", "universal-state.json"}  # estado runtime: vive en el proyecto
        # Artefactos del proyecto target que las skills documentan como entrada/salida del
        # target, no ficheros de la skill (bug 2026-12-18: se exigían dentro de la skill).
        SKIP_ARTIFACTS = {"mejoras.txt", "plan_qa.md", "structure.json",
                          "requirements.txt", "package.json"}
        kit_files = {"CONTRACT.md", "verify.py", "install.py", "ensure.py", "contract.py",
                     "schema.universal-state.v2.2.json", "injection_scan.py",
                     "remotes_guard.py"}  # cont. 41: ficheros del kit, resueltos en interop/  # ficheros del kit interop, no de la skill
        for d in sorted(declared):
            base_name = d.rsplit("/", 1)[-1]
            if d in SKIP_REQUIRED or base_name in SKIP_REQUIRED or base_name in SKIP_ARTIFACTS:
                continue
            if base_name in kit_files and os.path.exists(os.path.join(KIT, base_name)):
                continue  # fichero del kit: resuelto en interop/, no se exige en la skill
            if not os.path.exists(os.path.join(sroot, d.replace("/", os.sep))):
                add(name, "structure", f"ruta declarada en SKILL.md no existe: {d}", 1,
                    f"python skill_audit.py --only {name}")
        # §20 skills temporales: doble gate tmp- + temporary:true; broza = hallazgo.
        fm = ""
        if smd.startswith("---"):
            end_fm = smd.find("\n---", 3)
            fm = smd[:end_fm] if end_fm != -1 else ""
        is_tmp_name = name.startswith("tmp-")
        is_tmp_mark = re.search(r"(?m)^temporary:\s*true\s*$", fm) is not None
        if is_tmp_name != is_tmp_mark:
            add(name, "tmp", "doble gate §20 roto: tmp-* sin temporary:true o marcador sin prefijo", 1,
                f"python skill_audit.py --only {name}")
        if is_tmp_name or is_tmp_mark:
            m_exp = re.search(r"(?m)^tmp-expires:\s*(\d{4}-\d{2}-\d{2})\s*$", fm)
            if not m_exp:
                add(name, "tmp", "skill temporal sin tmp-expires (sin fecha de cierre, §20)", 1,
                    f"python skill_audit.py --only {name}")
            elif m_exp.group(1) < today:
                add(name, "tmp", f"skill temporal EXPIRADA ({m_exp.group(1)}): la spec cerró y la broza sigue — eliminar (§20)", 2,
                    f"python skill_audit.py --only {name}")
        else:
            for tn in tmp_names:
                if tn in smd:
                    add(name, "tmp", f"skill estable referencia la temporal {tn} (rompería al eliminarla, §20)", 1,
                        f"python skill_audit.py --only {name}")
        issues, todos, core = code_scan(sroot)
        for p, line, what, sev in issues:
            add(name, "code",
                f"{os.path.relpath(p, sroot).replace(chr(92), '/')}: {what} (L{line})", sev,
                f"python skill_audit.py --only {name}")
        rc, n, detail = run_pytest(os.path.join(sroot, "tests"))
        if rc is not None and rc != 0:
            add(name, "tests", f"pytest falla: {detail}", 2,
                f"python -m pytest {os.path.join(sroot, 'tests')} -q")
        # CONTRACT section 3 (Muxeator profile): no Qt in core/. ui/ is legitimate.
        for p in core:
            parts = os.path.relpath(p, sroot).replace("\\", "/").split("/")[:-1]
            if "core" not in parts:  # only under core/
                continue
            try:
                t = io.open(p, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            if re.search(r"^\s*(import|from)\s+PySide6", t, re.M):
                add(name, "architecture", f"PySide6 in core/: {os.path.relpath(p, sroot)}", 2,
                    f"python skill_audit.py --only {name}")
        print(f"[{name}] py={len(todos)} core={len(core)} issues_code={len(issues)} tests={detail}")
    n_high = sum(1 for f in findings if f["severity"] >= 2)
    print(f"== total: {len(skills)} skills, {len(findings)} hallazgos ({n_high} severity>=2)")
    if a.report:
        lines = [f"# Meta-auditoria de skills - {datetime.now(timezone.utc).strftime('%Y-%m-%d')} (UTC)",
                 f"Root: `{root}` | Canonico: CONTRACT v{canon_ver} SHA {canon_sha[:16]}...", ""]
        lines += ["| id | skill | area | sev | resumen |", "|---|---|---|---|---|"]
        for f in findings:
            lines.append(f"| {f['id']} | {f['skill']} | {f['area']} | {f['severity']} | {f['summary']} |")
        io.open(a.report, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print("informe:", a.report)
    if a.json:
        print(json.dumps({"canon_ver": canon_ver, "canon_sha": canon_sha, "findings": findings},
                         ensure_ascii=False, indent=1))
    return 1 if n_high else 0


if __name__ == "__main__":
    sys.exit(main())
