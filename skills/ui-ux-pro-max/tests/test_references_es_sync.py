"""Gate anti-drift de las traducciones ES de references/ (cont. 39).

La fuente canonica EN (verbatim upstream v2.15.0) manda; cada .es.md sella el
sha256 LF de su fuente en la cabecera de procedencia. Si alguien actualiza la
EN sin re-traduccion, test_sealed_hash_matches_source falla y obliga a
regenerar el ES (receta en NOTICE.md). Tambien se valida: markers de
procedencia, paridad de rule-ids y de encabezados EN/ES, y que los anclas
internas (#slug) de cada ES resuelvan contra sus propios encabezados.
"""
import hashlib
import re
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
REFS = SKILL / "references"
PAIRS = {"pro-rules.md": "pro-rules.es.md", "quick-reference.md": "quick-reference.es.md"}


def sha256_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def sealed_hash(es_text: str):
    m = re.search(r"sha256[^`\n]*`([0-9a-f]{64})`", es_text)
    return m.group(1) if m else None


def headings(text: str, level: int):
    out = []
    for line in text.splitlines():
        m = re.match(r"^(#{%d})\s+(.*)$" % level, line)
        if m:
            out.append(m.group(2).strip())
    return out


def gh_slug(heading_text: str) -> str:
    """Slug estilo github-slugger: minusculas, fuera puntuacion (se conserva
    \\w unicode, espacios y guiones), cada espacio -> un guion (sin colapsar,
    como GitHub)."""
    t = heading_text.strip().lower()
    t = re.sub(r"[`*_]", "", t)
    t = re.sub(r"[^\w\s-]", "", t, flags=re.UNICODE)
    return t.replace(" ", "-")


class ReferencesEsSyncTests(unittest.TestCase):
    def test_pairs_exist(self):
        for en, es in PAIRS.items():
            self.assertTrue((REFS / en).is_file(), en)
            self.assertTrue((REFS / es).is_file(), es)
            self.assertGreater((REFS / es).stat().st_size, 1000, es)

    def test_sealed_hash_matches_source(self):
        for en_name, es_name in PAIRS.items():
            with self.subTest(pair=en_name):
                es_text = (REFS / es_name).read_text(encoding="utf-8")
                sealed = sealed_hash(es_text)
                self.assertIsNotNone(sealed, "cabecera sin sha256 sellado en %s" % es_name)
                self.assertEqual(sealed, sha256_lf(REFS / en_name),
                                 "%s cambió sin re-traduccion: regenerar %s" % (en_name, es_name))

    def test_provenance_markers(self):
        for es_name in PAIRS.values():
            with self.subTest(file=es_name):
                text = (REFS / es_name).read_text(encoding="utf-8")
                for marker in ("Traducción al español", "ui-ux-pro-max-skill",
                               "manda la versión EN", "Next Level Builder", "v2.15.0"):
                    self.assertIn(marker, text, "marker ausente: %r en %s" % (marker, es_name))

    def test_rule_ids_parity_quick_reference(self):
        en_text = (REFS / "quick-reference.md").read_text(encoding="utf-8")
        es_text = (REFS / "quick-reference.es.md").read_text(encoding="utf-8")
        pat = r"^- `([a-z0-9-]+)` - "
        en_ids = re.findall(pat, en_text, flags=re.M)
        es_ids = re.findall(pat, es_text, flags=re.M)
        self.assertEqual(len(en_ids), len(es_ids), "recuento de rule-ids difiere")
        self.assertEqual(set(en_ids), set(es_ids), "rule-ids EN != ES")
        self.assertGreater(len(en_ids), 200)

    def test_heading_count_parity(self):
        for en_name, es_name in PAIRS.items():
            with self.subTest(pair=en_name):
                en_text = (REFS / en_name).read_text(encoding="utf-8")
                es_text = (REFS / es_name).read_text(encoding="utf-8")
                for level in (1, 2, 3):
                    self.assertEqual(len(headings(en_text, level)), len(headings(es_text, level)),
                                     "%s: encabezados H%d difieren EN/ES" % (en_name, level))

    def test_internal_links_resolve(self):
        for es_name in PAIRS.values():
            with self.subTest(file=es_name):
                text = (REFS / es_name).read_text(encoding="utf-8")
                slugs = {gh_slug(h) for h in headings(text, 1) + headings(text, 2) + headings(text, 3)}
                for target in re.findall(r"\]\(#([^)]+)\)", text):
                    self.assertIn(target, slugs, "ancla rota %r en %s" % (target, es_name))


if __name__ == "__main__":
    unittest.main()
