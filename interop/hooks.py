#!/usr/bin/env python
"""hooks.py — arranque de skills del kit interop (CONTRACT v2.4 §17).

`apply [--canon ROOT]`: inyecta idempotentemente el bloque marcador
`<!-- interop-bootstrap -->` al inicio de cada SKILL.md canon (tras el
frontmatter).

- Redaccion canon: fuente unica aqui (CANON_BLOCK, interpolado con la ruta del kit).
- Sobrevive cualquier edicion de SKILL.md: si el marcador ya existe, no toca nada.
- Si falta, se inyecta. Bloque gestionado por el kit; reversible via git o borrado manual.

Uso: python hooks.py apply [--canon <root>]   (default: canon del kit, ../skills)
"""
import io, hashlib, re
import os, sys

KIT_DIR = os.path.dirname(os.path.abspath(__file__))
CANON_BLOCK = (
    "<!-- interop-bootstrap v1 -->\n"
    "<!-- Gestionado por el kit interop (CONTRACT v2.4 §17). Inyectado/reparado por\n"
    "     ensure.py --apply-hooks; sobrevive a ediciones de SKILL.md; si se borra, se repara.\n"
    "     Kit: ~/.agents/interop -->\n"
    "\n"
    "- Al usar esta skill en un proyecto con kit interop: comprueba el contexto con\n"
    "  `ensure.py <ruta-del-proyecto>` (o `skill_pointers.py report <ruta>`).\n"
    "- El estado canon vive en `skill_state/` del proyecto; no reinventar ni duplicar.\n"
)


def canon_skills(canon_root):
    out = []
    if os.path.isdir(canon_root):
        for d in sorted(os.listdir(canon_root)):
            if d.startswith("tmp-"):  # §20: temporales no reciben hooks
                continue
            p = os.path.join(canon_root, d)
            if os.path.isfile(os.path.join(p, "SKILL.md")):
                out.append(d)
    return out


def inject(path, block):
    """Devuelve 'injected', 'survive' o 'skip' (sin frontmatter reconocible y ya con marcador)."""
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    if "<!-- interop-bootstrap" in t:
        return "survive"
    lines = t.split("\n")
    end = -1
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                end = i
                break
    block_lines = block.split("\n")[:-1]
    if end >= 0:
        new_lines = lines[: end + 1] + block_lines + lines[end + 1 :]
    else:
        new_lines = block_lines + lines
    with io.open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(new_lines))
    return "injected"


def apply(canon_root):
    canon_root = os.path.abspath(canon_root)
    stats = {"injected": 0, "survive": 0}
    for skill in canon_skills(canon_root):
        r = inject(os.path.join(canon_root, skill, "SKILL.md"), CANON_BLOCK)
        stats[r] += 1
        print("  %s: %s" % (skill, r))
    n = sum(stats.values())
    print(
        "SKILL-HOOKS: %d inyectados, %d ya presentes (canon: %d skills)"
        % (stats["injected"], stats["survive"], n)
    )
    return 0



def sync_sha(canon=None):
    """Re-sincroniza los pins SHA256 de CONTRACT.md de cada SKILL.md canon con el
    CONTRACT.md actual del kit (ritual de bump, CONTRACT §8). Cubre los formatos
    que usan las skills: pin en línea `- SHA256 CONTRACT.md: `<hash>`` (con o sin
    tramo de ruta, p.ej. `~/.agents/...` o absoluta — v0.6.4), pin inline
    `(SHA256 `<hash>`)` en líneas que mencionen CONTRACT.md y pin multi-línea
    `(SHA256\n `<hash>`)`. Idempotente: solo escribe si difiere."""
    canon = canon or os.path.join(KIT_DIR, "..", "skills")
    contract = os.path.join(KIT_DIR, "CONTRACT.md")
    canon_sha = hashlib.sha256(open(contract, "rb").read()).hexdigest()
    # v0.6.4 (Tier 1 triaje 2026-12-22): tolera tramo de ruta entre SHA256 y
    # CONTRACT.md (pines en línea con `~` o ruta absoluta). Blindado por
    # tests/test_kit_integrity.py (5 formatos + idempotencia + exclusiones §20).
    pat_line = re.compile(r"^(-\s*SHA256\s+[^\n]{0,100}?CONTRACT\.md:\s*`)([a-f0-9]{64})(`)", re.M)
    pat_inline = re.compile(r"(CONTRACT\.md[^\n]{0,60}?\(SHA256\s*`)([a-f0-9]{64})(`)")
    pat_multiline = re.compile(r"(CONTRACT\.md`?\s*\(SHA256\s*\n\s*`)([a-f0-9]{64})(`)")
    changed = 0
    for d in sorted(os.listdir(canon)):
        if d.startswith("tmp-"):  # §20: temporales sin pins
            continue
        skill_md = os.path.join(canon, d, "SKILL.md")
        if not os.path.exists(skill_md):
            continue
        t = open(skill_md, encoding="utf-8").read()
        new = pat_line.sub(lambda m: m.group(1) + canon_sha + m.group(3), t)
        # Pin inline en la misma línea que la mención CONTRACT.md.
        new = pat_inline.sub(lambda m: m.group(1) + canon_sha + m.group(3), new)
        # Pin multi-línea (formato security-audit): CONTRACT.md` (SHA256\n  `<hash>`.
        # El procesado anterior era línea a línea y se saltaba este caso: el pin
        # quedaba stale y skill_audit lo reportaba (canon-v0.6.1).
        new = pat_multiline.sub(lambda m: m.group(1) + canon_sha + m.group(3), new)
        if new != t:
            open(skill_md, "w", encoding="utf-8").write(new)
            changed += 1
    return "CONTRACT-SHA: %d sincronizado(s) a %s" % (changed, canon_sha[:12])

def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["apply", "sync-sha"])
    ap.add_argument("--canon", default=os.path.join(KIT_DIR, "..", "skills"))
    a = ap.parse_args()
    if a.cmd == "apply":
        return apply(a.canon)
    if a.cmd == "sync-sha":
        print(sync_sha(a.canon))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
