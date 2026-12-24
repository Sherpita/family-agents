"""Gate de regresión: el canon no debe acumular estado runtime de proyectos.

Antecedente: ``skills/.muxeator`` (estado runtime de Muxeator) apareció dos
veces (2026-12-18 y 2026-12-19) porque los runners no interactivos del
harness carecen de APPDATA/USERPROFILE y apuntan HOME a ``canon\\skills``;
``muxeator.config.app_data_dir()`` cae a ``Path.home()/".muxeator"`` y lo
creaba con mkdir. Causa raíz fijada en ``tests/conftest.py`` de Muxeator
(fixture ``_isolate_user_state``). Este gate falla si algo así reaparece en
el canon, para que la vigilancia no dependa de la memoria de nadie.
"""
import os
import pathlib
import sys

CANON = pathlib.Path(__file__).resolve().parents[1]
FORBIDDEN_NAMES = {".muxeator", "unsloth-tmp", ".tmp_tests"}
# Artefactos runner del harness (idea cont. 14, 2026-12-22): llamadas sandbox
# abortadas dejan restos studio_exec_*.py; el gate de DIRECTORIOS no cubría
# ficheros. SELF excluye el propio runner cuando los tests corren bajo sandbox.
SELF = os.path.normcase(os.path.abspath(sys.argv[0])) if sys.argv and sys.argv[0] else ""
SCAN_DIRS = ("", "skills", "interop")
# Infraestructura legítima del canon (no son fugas de estado runtime).
SKIP = {".git", ".pytest_cache", "__pycache__", ".venv", "venv", "node_modules",
        ".mypy_cache", ".ruff_cache", "quarantine", "archive"}


def _offenders():
    found = []
    for rel in SCAN_DIRS:
        d = CANON / rel if rel else CANON
        if not d.exists():
            continue
        for child in d.iterdir():
            if not child.is_dir() or child.name in SKIP:
                continue
            if child.name in FORBIDDEN_NAMES or child.name.startswith("tmp-"):
                found.append(str(child.relative_to(CANON)))
            elif child.name.startswith("."):
                found.append(str(child.relative_to(CANON)))
    return sorted(found)


def _offender_files():
    found = []
    for rel in SCAN_DIRS:
        d = CANON / rel if rel else CANON
        if not d.exists():
            continue
        for child in d.iterdir():
            if not child.is_file():
                continue
            if os.path.normcase(str(child)) == SELF:
                continue
            if child.name.startswith("studio_exec_") and child.suffix == ".py":
                found.append(str(child.relative_to(CANON)))
    return sorted(found)


def test_no_runtime_file_leaks_in_canon():
    """Ficheros runner del harness (studio_exec_*.py) abortados: nunca deben
    quedar en canon. Protocolo al detectarlos: cuarentena/ con manifiesto."""
    offenders = _offender_files()
    assert not offenders, (
        "fuga de ficheros runner en canon (cuarentena/ con manifiesto): "
        + ", ".join(offenders))


def test_no_runtime_state_dirs_in_canon():
    """Ni estado runtime de proyectos ni dot-directories sueltos en canon."""
    offenders = _offenders()
    assert not offenders, (
        "fuga de estado runtime en canon (ver quarantine/ para el protocolo): "
        + ", ".join(offenders)
    )
