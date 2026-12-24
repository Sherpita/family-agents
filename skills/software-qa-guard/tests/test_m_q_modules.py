"""Tests de los módulos runtime M-Q1..M-Q4 (software-qa-guard).

Ejecutable: python tests/test_m_q_modules.py  (o pytest).
Cada test usa un proyecto temporal aislado.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from qa import finding_registry, gatekeeper, qa_visual, standardizer

TESTS = []


def qa_case(fn):
    TESTS.append(fn)
    return fn


# Higiene (P1 2026-12-18; refinamiento 2026-12-22 Tier 1): el árbol temporal usa
# el tempfile del sistema (mkdtemp por defecto) — nunca ensucia el repo con
# .tmp_tests; cada dir creado se elimina con atexit (doble red: la suite no deja
# broza ni en fallo).
import atexit

_TMP_DIRS = []


def _tmp_project():
    d = tempfile.mkdtemp(prefix="sqg_tests_")
    _TMP_DIRS.append(d)
    return None, d


atexit.register(lambda: [shutil.rmtree(d, ignore_errors=True) for d in _TMP_DIRS])


@qa_case
def test_record_crea_finding():
    _, project = _tmp_project()
    f = finding_registry.record(project, area="ui-ux", summary="Contraste insuficiente en botones",
                                repro="python qa_check.py", severity=5, input_hash="a" * 64, signal="S03")
    assert f["id"] == "FQ-0001"
    assert f["severity"] == 3
    assert f["status"] == "open"
    assert f["input_hash"] == "a" * 64
    assert f["repro"] == "python qa_check.py"
    path = os.path.join(project, "qa", "findings.json")
    assert os.path.exists(path)
    data = json.load(open(path, encoding="utf-8"))
    assert data["schema"] == "qa-findings/1.0"


@qa_case
def test_record_idempotente():
    _, project = _tmp_project()
    f1 = finding_registry.record(project, area="qa", summary="Estructura desorganizada", input_hash="b" * 64)
    f2 = finding_registry.record(project, area="qa", summary="Estructura desorganizada", input_hash="b" * 64)
    assert f1["id"] == f2["id"]
    assert len(finding_registry.findings(project)) == 1


@qa_case
def test_record_input_cambia_nuevo_id():
    _, project = _tmp_project()
    f1 = finding_registry.record(project, area="qa", summary="X", input_hash="c" * 64)
    f2 = finding_registry.record(project, area="qa", summary="X", input_hash="d" * 64)
    assert f1["id"] == "FQ-0001" and f2["id"] == "FQ-0002"
    assert len(finding_registry.findings(project)) == 2


@qa_case
def test_close_y_evento():
    _, project = _tmp_project()
    f = finding_registry.record(project, area="qa", summary="Y", input_hash="e" * 64)
    finding_registry.close(project, f["id"], "pytest -q")
    fs = finding_registry.findings(project)
    assert fs[0]["status"] == "closed"
    assert fs[0]["verification"]["cmd"] == "pytest -q"
    log = open(os.path.join(project, "skill_state", "events", "events.jsonl"), encoding="utf-8").read()
    assert '"type": "qa_finding"' in log
    assert '"type": "qa_finding_closed"' in log


@qa_case
def test_stats():
    _, project = _tmp_project()
    f1 = finding_registry.record(project, area="qa", summary="Z1", input_hash="f" * 64)
    finding_registry.record(project, area="qa", summary="Z2", input_hash="1" * 64)
    finding_registry.close(project, f1["id"], "ok")
    s = finding_registry.stats(project)
    assert s["total"] == 2 and s["open"] == 1 and s["closed"] == 1


@qa_case
def test_structure_checks_y_contaminacion():
    d, project = _tmp_project()
    open(os.path.join(project, "README.md"), "w").write("# demo\n")
    os.makedirs(os.path.join(project, "tests"))
    open(os.path.join(project, "pyproject.toml"), "w").write("[project]\n")
    open(os.path.join(project, ".gitignore"), "w").write("*.tmp\n")
    os.makedirs(os.path.join(project, ".github", "workflows"))
    open(os.path.join(project, "_tmp.txt"), "w").write("basura\n")
    sc = standardizer.structure_checks(project)
    assert sc["score"] == 1.0, sc
    assert "_tmp.txt" in sc["root_pollution"]


@qa_case
def test_soc1_payload():
    d, project = _tmp_project()
    out = standardizer.standardize(project)
    payload = out["soc1_payload"]
    assert payload["modulos"] == ["M-Q3"]
    assert payload["artifacts"]["qa/structure.json"]["hash_ref"].startswith("hash://")
    digest = payload["artifacts"]["qa/structure.json"]["sha256"]
    assert digest == hashlib.sha256(open(os.path.join(project, "qa", "structure.json"), "rb").read()).hexdigest()
    assert any(e["type"] == "script" for e in payload["evidence"])


@qa_case
def test_integrity_check():
    d, project = _tmp_project()
    before = standardizer.integrity_check(project)
    assert any("interop_state" in i for i in before["issues"])
    finding_registry.record(project, area="qa", summary="W", input_hash="a" * 64)
    after = standardizer.integrity_check(project)
    assert after["issues"] == [] and after["findings"] == 1


@qa_case
def test_gatekeeper_bloquea_si_gate_falla():
    _, project = _tmp_project()
    r = gatekeeper.done(project, gates_results={"pytest": False, "verify_contract": True},
                        artifact_hashes={"qa/structure.json": "a" * 64})
    assert r["status"] == "blocked"
    assert any("pytest" in reason for reason in r["reasons"])


@qa_case
def test_gatekeeper_requiere_cambio_hash():
    _, project = _tmp_project()
    h1, h2 = "a" * 64, "b" * 64
    gates = {"pytest": True, "verify_contract": True}
    r1 = gatekeeper.done(project, gates_results=gates, artifact_hashes={"qa/structure.json": h1})
    assert r1["status"] == "done"
    r2 = gatekeeper.done(project, gates_results=gates, artifact_hashes={"qa/structure.json": h1})
    assert r2["status"] == "blocked" and any("cambio de hash" in reason for reason in r2["reasons"])
    r3 = gatekeeper.done(project, gates_results=gates, artifact_hashes={"qa/structure.json": h2})
    assert r3["status"] == "done"


@qa_case
def test_visual_check_y_preflight():
    d, project = _tmp_project()
    finding_registry.record(project, area="ui-ux", summary="S03", input_hash="c" * 64, severity=2, signal="S03")
    vc = qa_visual.visual_check(project)
    assert vc["sloppiness"] == "medium"
    assert vc["signals"][0]["id"] == "S03" and vc["signals"][0]["max_severity"] == 2
    assert qa_visual.pre_flight(project)["ready"] is True
    finding_registry.record(project, area="ui-ux", summary="S05", input_hash="d" * 64, severity=3, signal="S05")
    assert qa_visual.visual_check(project)["sloppiness"] == "heavy"
    assert qa_visual.pre_flight(project)["ready"] is False


@qa_case
def test_verify_artifact():
    d, project = _tmp_project()
    path = os.path.join(project, "qa", "structure.json")
    os.makedirs(os.path.dirname(path))
    open(path, "w").write("ok")
    expected = hashlib.sha256(open(path, "rb").read()).hexdigest()
    assert qa_visual.verify_artifact(project, path, expected)["ok"] is True
    open(path, "a").write("x")
    assert qa_visual.verify_artifact(project, path, expected)["ok"] is False
    assert qa_visual.verify_artifact(project, os.path.join(project, "no.txt"))["exists"] is False


@qa_case
def test_eventos_append_only():
    _, project = _tmp_project()
    finding_registry.record(project, area="qa", summary="A1", input_hash="9" * 64)
    finding_registry.record(project, area="qa", summary="A2", input_hash="0" * 64)
    lines = open(os.path.join(project, "skill_state", "events", "events.jsonl"), encoding="utf-8").read().splitlines()
    qa_lines = [json.loads(l) for l in lines if json.loads(l).get("type") == "qa_finding"]
    assert len(qa_lines) == 2
    state = json.load(open(os.path.join(project, "skill_state", "interop_state.json"), encoding="utf-8"))
    assert "software-qa-guard" in state["zones"]


if __name__ == "__main__":
    ok = 0
    for fn in TESTS:
        try:
            fn()
            ok += 1
            print(f"OK   {fn.__name__}")
        except Exception as e:
            print(f"FAIL {fn.__name__}: {e}")
            sys.exit(1)
    print(f"{ok}/{len(TESTS)} OK")
    for d in _TMP_DIRS:
        shutil.rmtree(d, ignore_errors=True)
