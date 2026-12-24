"""tests/test_agentsmd.py — auto-adaptación de la plantilla AGENTS.md (idea cont. 14, 2026-12-22).

Cubre: detect_facts determinista, render con versión viva del contrato (sin
v2.2.0 stale ni universal-state.json), propuesta adaptada (sin placeholders
huérfanos — bug del TEMPLATE crudo) y scan verde contra la plantilla renderida.
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "interop"))

import agentsmd  # noqa: E402
import contract  # noqa: E402


def _mk_project(tmp_path, *, ruff=False, pkg=False):
    proj = tmp_path / "DemoProject"
    proj.mkdir()
    (proj / "src").mkdir()
    (proj / "tests").mkdir()
    (proj / "__pycache__").mkdir()          # infra: nunca debe salir en layout
    (proj / "skill_state").mkdir()          # estado kit: nunca debe salir
    (proj / "pyproject.toml").write_text(
        "[project]\nname='demo'\n\n[tool.pytest.ini_options]\n", encoding="utf-8")
    if ruff:
        with open(proj / "pyproject.toml", "a", encoding="utf-8") as f:
            f.write("\n[tool.ruff]\n")
    if pkg:
        (proj / "package.json").write_text(
            json.dumps({"scripts": {"test": "vitest run", "lint": "eslint ."}}),
            encoding="utf-8")
    return proj


def test_detect_facts_layout_and_stack(tmp_path):
    proj = _mk_project(tmp_path)
    f = agentsmd.detect_facts(str(proj))
    assert f["layout"] == ["src/", "tests/"]     # determinista, ordenado, sin infra
    assert "Python" in f["stack"]
    assert "pytest -q" in f["gates"]
    assert "ruff check ." not in f["gates"]      # sin config -> no se inventa


def test_detect_facts_ruff_and_node(tmp_path):
    proj = _mk_project(tmp_path, ruff=True, pkg=True)
    f = agentsmd.detect_facts(str(proj))
    assert "ruff check ." in f["gates"]
    assert "Node.js" in f["stack"]
    assert "npm test" in f["gates"] and "npm run lint" in f["gates"]


def test_detect_facts_caps_and_tolerates_garbage(tmp_path):
    proj = _mk_project(tmp_path)
    for i in range(20):
        (proj / ("dir%02d" % i)).mkdir()
    (proj / "package.json").write_text("{not json", encoding="utf-8")
    f = agentsmd.detect_facts(str(proj))
    assert len(f["layout"]) <= 12
    assert len(f["gates"]) <= 6
    assert "Node.js" in f["stack"]               # presence del fichero basta p/ stack


def test_render_uses_live_contract_and_real_state_path(tmp_path):
    r = agentsmd.render_template(str(_mk_project(tmp_path)))
    assert ("v" + contract.contract_version()) in r
    assert "v2.2.0" not in r                      # versión stale erradicada
    assert "universal-state.json" not in r        # ruta incorrecta erradicada
    assert "skill_state/interop_state.json" in r
    assert "{{" not in r                          # sin placeholders huérfanos


def test_proposal_is_adapted_not_raw_template(tmp_path):
    proj = _mk_project(tmp_path)
    action, _detail, _ineff = agentsmd.ensure(str(proj))
    assert action == "PROPOSE"
    prop = os.path.join(str(proj), ".agents", "proposals", "AGENTS.md.proposed")
    t = io.open(prop, encoding="utf-8").read()
    assert "{{" not in t                          # bugfix: antes era TEMPLATE crudo
    assert "DemoProject" in t
    assert "pytest -q" in t
    assert "src/`, `tests/" in t


def test_scan_green_on_rendered_template(tmp_path):
    proj = _mk_project(tmp_path)
    (proj / "AGENTS.md").write_text(agentsmd.render_template(str(proj)), encoding="utf-8")
    r = agentsmd.scan(str(proj))
    assert not r["missing"]
    assert not any("comandos" in e for e in r["inefficiencies"])
    assert not any("contrato" in e for e in r["inefficiencies"])
