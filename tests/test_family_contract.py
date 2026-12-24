# -*- coding: utf-8 -*-
"""test_family_contract.py — gate del dominio FAMILY (CONTRACT v2.9.0 S23).

Audita automaticamente las clausulas B1-B7 del roster: family.json <-> skills/
<-> frontmatter SKILL.md (B1), cero PII en el roster (B2), seccion CONTRACT
S23 vigente, nombre de publicacion family-agents y status/competencias validos.

Ejecutable: python tests/test_family_contract.py  (o pytest tests/)
"""
from __future__ import annotations

import importlib.util
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_spec = importlib.util.spec_from_file_location(
    "publish_audit", os.path.join(ROOT, "interop", "publish_audit.py"))
pa = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pa)

with open(os.path.join(ROOT, "family.json"), encoding="utf-8") as f:
    FAMILY = json.load(f)
SKILLS_DIR = os.path.join(ROOT, "skills")


def _fm(path):
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.startswith("---") or out:
                m = re.match(r"^(name|version):\s*(.+?)\s*$", line)
                if m and m.group(1) not in out:
                    out[m.group(1)] = m.group(2)
    return out


def _members():
    return {m["name"]: m for m in FAMILY["skills"]}


def test_roster_schema_and_domain():
    assert FAMILY["schema"] == "family.v1"
    assert FAMILY["name"] == "FAMILY"
    assert FAMILY["domain"] == "family-agents"  # B5: nombre de publicacion acordado
    assert FAMILY["skills"], "roster vacio"


def test_b1_roster_matches_skills_dir():
    disk = sorted(d for d in os.listdir(SKILLS_DIR)
                  if os.path.isdir(os.path.join(SKILLS_DIR, d)) and not d.startswith((".", "_")))
    assert sorted(_members()) == disk, "drift roster <-> skills/ (B1)"


def test_b1_versions_match_frontmatter():
    for name, m in _members().items():
        fm = _fm(os.path.join(SKILLS_DIR, name, "SKILL.md"))
        assert m["version"] == fm.get("version"), f"{name}: roster {m['version']} != SKILL.md {fm.get('version')} (B1)"


def test_members_fields_valid():
    for name, m in _members().items():
        assert m.get("status") == "active", f"{name}: status inválido"
        comps = m.get("competencies")
        assert isinstance(comps, list) and comps and all(isinstance(c, str) and c.strip() for c in comps), \
            f"{name}: competencias vacias (B1)"


def test_b2_no_pii_in_roster():
    errs = [f for f in pa.findings_for_text("family.json",
            json.dumps(FAMILY, ensure_ascii=False, indent=2)) if f[0] == "ERROR"]
    assert not errs, f"PII en family.json (B2): {errs}"


def test_contract_family_section_live():
    with open(os.path.join(ROOT, "interop", "CONTRACT.md"), encoding="utf-8") as f:
        c = f.read()
    assert "## 23. FAMILY" in c, "CONTRACT sin seccion FAMILY (S23)"
    assert re.search(r"v2\.\d+\.\d+", c.splitlines()[0]), "CONTRACT header sin version v2.x.y"
    assert "### 23.2" in c, "CONTRACT sin S23.2 publicacion en verde"
    assert "family-agents" in c and "B1" in c and "B7" in c


def test_repo_workflow_section_live():
    with open(os.path.join(ROOT, "interop", "CONTRACT.md"), encoding="utf-8") as f:
        c = f.read()
    assert "### 23.1" in c, "CONTRACT sin sistema canonico de repos (S23.1)"
    for token in ("export", "0 ERRORs", "NUNCA se pushea", "aprobación explícita", "GCM", "B1-B7"):
        assert token in c.split("### 23.1")[1].split("## 24.")[0], f"S23.1 sin '{token}'"
    assert re.search(r"v2\.\d+\.\d+", c.splitlines()[0]), "CONTRACT header sin version v2.x.y"


if __name__ == "__main__":
    import sys
    fails = 0
    for fn in [test_roster_schema_and_domain, test_b1_roster_matches_skills_dir,
               test_b1_versions_match_frontmatter, test_members_fields_valid,
               test_b2_no_pii_in_roster, test_contract_family_section_live,
               test_repo_workflow_section_live]:
        try:
            fn(); print("PASS", fn.__name__)
        except AssertionError as e:
            fails += 1; print("FAIL", fn.__name__, e)
    sys.exit(1 if fails else 0)
