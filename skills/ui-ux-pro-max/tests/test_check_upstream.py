"""Tests offline de scripts/check-upstream.py (vigilancia upstream, cont. 39).

NO usan red: el feed se simula con un atom fixture servido via file:// y la
version esperada se inyecta con --expect. El parseo de NOTICE.md real se
prueba contra la fuente unica del canon (si alguien retoca la linea **Origen:**,
este test avisa).
"""
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
SCRIPT = SKILL / "scripts" / "check-upstream.py"
NOTICE = SKILL / "NOTICE.md"

# Fixture deliberadamente DESORDENADO (mas antiguo primero) para probar la
# defensa de check-upstream.py de elegir por <updated>, no por posicion.
FIXTURE_ATOM = """<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Release notes from ui-ux-pro-max-skill</title>
  <updated>2026-08-12T09:35:02Z</updated>
  <entry>
    <id>tag:github.com,1106996539:Repository/1/v2.14.2</id>
    <updated>2026-08-12T09:35:02Z</updated>
    <title>v2.14.2</title>
  </entry>
  <entry>
    <id>tag:github.com,1106996539:Repository/1/v2.15.0</id>
    <updated>2026-08-13T17:12:11Z</updated>
    <title>v2.15.0</title>
  </entry>
  <entry>
    <id>tag:github.com,1106996539:Repository/1/v9.9.9</id>
    <updated>2026-09-01T00:00:00Z</updated>
    <title>v9.9.9</title>
  </entry>
</feed>
"""


def load_module():
    spec = importlib.util.spec_from_file_location("check_upstream", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_cli(*args, timeout=60):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, cwd=str(SKILL),
    )


class CheckUpstreamTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.feed = Path(cls._tmp.name) / "releases.atom"
        cls.feed.write_text(FIXTURE_ATOM, encoding="utf-8", newline="\n")
        cls.feed_uri = cls.feed.as_uri()

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_help_resolves(self):
        r = run_cli("--help")
        self.assertEqual(r.returncode, 0, r.stderr[-400:])

    def test_aligned_rc0(self):
        r = run_cli("--feed", self.feed_uri, "--expect", "v9.9.9")
        self.assertEqual(r.returncode, 0, r.stderr[-400:])
        self.assertIn("ALINEADO", r.stdout)

    def test_newer_release_rc1(self):
        r = run_cli("--feed", self.feed_uri, "--expect", "v2.15.0")
        self.assertEqual(r.returncode, 1)
        self.assertIn("NUEVA RELEASE", r.stdout)

    def test_older_upstream_anomaly_rc1(self):
        r = run_cli("--feed", self.feed_uri, "--expect", "v10.0.0")
        self.assertEqual(r.returncode, 1)
        self.assertIn("ANOMALIA", r.stdout)

    def test_unreadable_feed_rc2(self):
        missing = Path(tempfile.gettempdir()) / "no_existe_check_upstream.atom"
        r = run_cli("--feed", missing.as_uri(), "--expect", "v2.15.0")
        self.assertEqual(r.returncode, 2)
        self.assertIn("NO DETERMINABLE", r.stdout)

    def test_latest_picked_by_updated_not_position(self):
        mod = load_module()
        self.assertEqual(mod.fetch_latest_tag(self.feed_uri), "v9.9.9")

    def test_real_notice_yields_ingested_version(self):
        mod = load_module()
        # Fuente unica: si cambia la linea **Origen:** de NOTICE.md, revalide.
        self.assertEqual(mod.parse_expected_notice(NOTICE), "2.15.0")

    def test_notice_without_origen_rc2(self):
        mod = load_module()
        with tempfile.TemporaryDirectory() as tmp:
            bogus = Path(tmp) / "NOTICE.md"
            bogus.write_text("# sin origen\n", encoding="utf-8")
            self.assertIsNone(mod.parse_expected_notice(bogus))
            r = run_cli("--feed", self.feed_uri, "--notice", str(bogus))
            self.assertEqual(r.returncode, 2)
            self.assertIn("NO DETERMINABLE", r.stdout)


if __name__ == "__main__":
    unittest.main()
