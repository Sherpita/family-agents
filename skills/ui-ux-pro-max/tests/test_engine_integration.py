"""Smoke de integracion del motor ui-ux-pro-max desde el canon.

NO es upstream: valida que motor + catalogo funcionan desde skills/ui-ux-pro-max/
y que los artefactos de ingesta (NOTICE/LICENSE/manifest) estan presentes.
Rapido (<30s) para skill_audit y pytest del canon.
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
SEARCH = SKILL / "scripts" / "search.py"
VALIDATE = SKILL / "scripts" / "validate_data.py"


def run_search(*args, timeout=120):
    return subprocess.run(
        [sys.executable, str(SEARCH), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, cwd=str(SKILL),
    )


class EngineSmoke(unittest.TestCase):
    def test_search_files_exist(self):
        self.assertTrue(SEARCH.is_file())
        self.assertTrue(VALIDATE.is_file())

    def test_domain_style_returns_results(self):
        r = run_search("glassmorphism dark", "--domain", "style", "-n", "3")
        self.assertEqual(r.returncode, 0, r.stderr[-400:])
        self.assertTrue(r.stdout.strip(), "salida vacia en --domain style")

    def test_design_system_tokens_css(self):
        r = run_search("coffee shop menu", "--design-system", "--tokens", "css")
        self.assertEqual(r.returncode, 0, r.stderr[-400:])
        self.assertIn("--color-", r.stdout)

    def test_stack_pyside6_qss(self):
        r = run_search("dark mode", "--stack", "pyside6-qss", "-n", "3")
        self.assertEqual(r.returncode, 0, r.stderr[-400:])
        self.assertTrue(r.stdout.strip(), "stack pyside6-qss sin resultados")

    def test_validate_data_ok(self):
        r = subprocess.run(
            [sys.executable, str(VALIDATE)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=120, cwd=str(SKILL),
        )
        self.assertEqual(r.returncode, 0, (r.stdout + r.stderr)[-600:])

    def test_ingest_artifacts(self):
        notice = (SKILL / "NOTICE.md").read_text(encoding="utf-8")
        self.assertIn("Next Level Builder", notice)
        self.assertIn("MIT", notice)
        self.assertTrue((SKILL / "LICENSE").is_file())
        summary = json.loads((SKILL / "data" / "catalog-summary.json").read_text(encoding="utf-8"))
        self.assertIn("verifiedAt", summary)
        self.assertIn("counts", summary)


if __name__ == "__main__":
    unittest.main()
