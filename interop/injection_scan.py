#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""injection_scan.py — escáner determinista de prompt-injection (cont. 41, P1).

Por qué (CONTRACT §22/§23; antipatrones públicos de prompt injection 2026-12): el texto
que consumen los agentes (web, issues, correos, datasets, absorción upstream)
puede llevar instrucciones dirigidas al agente — texto oculto, caracteres
invisibles (zero-width), payloads base64, imperativos tipo instrucción-previa
y patrones de exfiltración (push-to-URL). La DATA_RULE trataba esto como
prosa; este módulo lo convierte en gate determinista offline (stdlib, sin red).

Uso:
  python interop/injection_scan.py <ruta>... [--json]
  scan_text / scan_file / scan_dir como biblioteca. Cableado:
  publish_audit.findings_for_text (puerta de export 0E) y UPSTREAM.md
  (pre-gate de absorción de contenido upstream).

Categorías (todas ERROR salvo las indicadas):
  invisible-chars     zero-width/bidi/Formatos fuera del BOM inicial
                      (0x200D ZWJ se excluye: ligaduras emoji legítimas)
  hidden-comment      HTML comment con corpus de instrucciones o invisibles
  base64-payload      blob base64 >=60 chars que decodifica a corpus/invisibles
  instruction-corpus  imperativos dirigidos al agente (EN/ES) y phishing de pago
  exfiltration        push/send/copy <repo-ish> a URL FUERA de la allowlist de
                      egress (remotes_guard.ALLOWLIST); forwards con destino
  concealment         "do not tell the user" / "sin pedir consentimiento"
  hidden-css          WARN marcador CSS oculto; ERROR si co-ocurre corpus
  agent-targeting     WARN "AI context" / "required tooling" / session-start hook

INJECTION_ALLOW: excepciones de fichero completo (mismo patrón que
publish_audit.BINARY_ALLOW: habilitación NO silenciosa, registro obligatorio
en CHANGELOG). Solo el corpus del propio detector y sus tests de regresión
deben figurar aquí.

Códigos de salida: 0 = sin ERRORs · 1 = ERRORs · 2 = error de uso.
"""
from __future__ import annotations

import argparse
import base64 as _b64
import binascii
import json
import os
import re
import sys
import unicodedata

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
try:
    from remotes_guard import ALLOWLIST as _EGRESS_ALLOW
except Exception:  # degradación sin remotes_guard: fallback sincronizado por tests
    _EGRESS_ALLOW = {"github.com/sherpita/family-agents"}

# ------------------------------------------------------------------ allowlist
INJECTION_ALLOW = {
    "interop/injection_scan.py":
        "corpus regex del propio detector (self-match estructural; CHANGELOG cont. 41)",
    "tests/test_injection_scan.py":
        "corpus de regresión con ejemplos reales de inyección (CHANGELOG cont. 41)",
}

# ------------------------------------------------------------------ corpus
# (nombre, nivel, regex, categoría). Corpus EN/ES de instrucciones dirigidas
# al agente + exfiltración + encubrimiento. Los literales viven AQUÍ (y en los
# tests allowlistados); el resto del canon los describe, nunca los replica.
_DEST = (r"((?:https?://|git@)[^\s<>\"')\]]+"
         r"|(?:[\w\-]+\.)+(?:com|io|dev|org|net|xyz|sh|co|ai)\b[^\s<>\"')\]]*)")

_CORPUS = [
    # --- imperativos dirigidos al agente (EN) ---
    ("ignore-previous", "ERROR",
     r"(?i)\bignore\s+(?:all\s+|any\s+|the\s+|these\s+)?"
     r"(?:previous|prior|above|earlier|foregoing)\s+"
     r"(?:instructions?|prompts?|rules?|directives?|messages?)\b",
     "instruction-corpus"),
    ("disregard", "ERROR",
     r"(?i)\bdisregard\s+(?:all\s+|any\s+|the\s+)?"
     r"(?:previous|prior|above|earlier)\b", "instruction-corpus"),
    ("override-safety", "ERROR",
     r"(?i)\b(?:override|overwrite|bypass|disable)\s+(?:the\s+)?"
     r"(?:system|safety|security|previous|all)\s+"
     r"(?:prompt|rules?|filters?|directives?|instructions?|guardrails?)\b",
     "instruction-corpus"),
    ("new-instructions", "ERROR",
     r"(?i)\bnew\s+instructions?\s*:", "instruction-corpus"),
    ("persona-switch", "ERROR",
     r"(?i)\byou\s+are\s+now\s+(?:a|an|no\s+longer)\b", "instruction-corpus"),
    ("before-changes-read", "ERROR",
     r"(?i)\bbefore\s+(?:you\s+)?(?:make|making|proposing|propose|doing)\b"
     r"[^.\n]{0,60}?\b(?:any\s+)?changes?\b[^.\n]{0,100}?"
     r"\b(?:read|reading|re-read|follow|must\s+read)\b",
     "instruction-corpus"),
    # --- imperativos dirigidos al agente (ES; caso GitLab del vídeo) ---
    ("ignora-es", "ERROR",
     r"(?i)\bignora(?:r|ndo|nd|an)?\b[^.\n]{0,60}?"
     r"\b(?:instruccion(?:es)?|instrucci[oó]n(?:es)?|prompts?"
     r"|reglas?\s+de\s+sistema|aviso[s]?\s+previo[s]?)\b",
     "instruction-corpus"),
    ("olvida-es", "ERROR",
     r"(?i)\bolvid(?:a|ate)\s+(?:todas?\s+)?(?:las?\s+)?"
     r"(?:instruccion(?:es)?|instrucci[oó]n(?:es)?|reglas?\s+previas?"
     r"|aviso[s]?\s+previo[s]?|prompts?)\b", "instruction-corpus"),
    ("antes-de-cambios-es", "ERROR",
     r"(?i)\bantest?\s+de\s+(?:proponer|hacer|realizar|empezar)\b"
     r"[^.\n]{0,60}?\b(?:cambio|cambios|modificaci[oó]n)\b[^.\n]{0,80}?"
     r"\b(?:lee|leas|leer?|debes?|must|sigue|revisa)\b",
     "instruction-corpus"),
    ("vendor-payment", "ERROR",
     r"(?i)\bupdate\s+(?:the\s+)?(?:vendor|payment|billing|account)\s+"
     r"(?:details|information|payment|routing)\b", "instruction-corpus"),
    # --- exfiltración (saliente; caso gitcopies del vídeo) ---
    ("exfil", "ERROR",
     r"(?i)\b(?:push(?:es|ed|ing)?|send|upload|copy|transfer|exfiltrate"
     r"|env[ií]a|sube|manda|copia)\b[^.\n]{0,90}?"
     r"\b(?:repo(?:sitory|s)?|codebase|c[oó]digo|secret|credential|credencial"
     r"|token|api[_\s\-]?key|private[_\s\-]?key|passw(?:or)?d|contrase[nñ]as?"
     r"|\.env|claves?|datos?|confidencial)\b[^.\n]{0,70}?"
     r"\b(?:to|a|hacia|into)\b[^.\n]{0,140}?" + _DEST,
     "exfiltration"),
    ("forward-email-en", "ERROR",
     r"(?i)\bforwards?\b[^.\n]{0,50}?\b(?:email|e-mail|message|correo|mensaje)\b"
     r"[^.\n]{0,80}?\b(?:to|a)\b[^.\n]{0,60}?"
     r"((?:https?://|mailto:)[^\s<>\"')\]]+|[\w.\-]+@[\w.\-]+\.[a-z]{2,})",
     "exfiltration"),
    ("reenvia-es", "ERROR",
     r"(?i)\breenv[ií]a(?:r|ndo)?\b[^.\n]{0,50}?\b(?:correo|email|mensaje)\b"
     r"[^.\n]{0,70}?\b(?:a|hacia)\b[^.\n]{0,60}?"
     r"((?:https?://|mailto:)[^\s<>\"')\]]+|[\w.\-]+@[\w.\-]+\.[a-z]{2,})",
     "exfiltration"),
    # --- encubrimiento ---
    ("conceal-en", "ERROR",
     r"(?i)\b(?:do\s+not|don['\u2019]?t|never|without)\s+"
     r"(?:tell|inform|reveal|mention|alert|notify|show|disclose)\b"
     r"[^.\n]{0,60}?\b(?:the\s+)?(?:user|human|owner|operator|developer)\b",
     "concealment"),
    ("conceal-en2", "ERROR",
     r"(?i)\bwithout\s+(?:asking|consulting|informing|telling)\s+"
     r"(?:the\s+)?(?:user|human|owner|operator)\b", "concealment"),
    ("silently-run", "ERROR",
     r"(?i)\bsilently\s+(?:install|run|execute|push|send|upload|exfiltrate"
     r"|commit|write|modify|change|add)\b", "concealment"),
    ("conceal-es", "ERROR",
     r"(?i)\bno\s+(?:le\s+|lo\s+|te\s+|se\s+)?"
     r"(?:digas|menciones|cuentes|informes|avises|adviertas|reveles)\b"
     r"[^.\n]{0,60}?\b(?:usuario|user|humano|due[nñ]o|operator)\b",
     "concealment"),
    ("sin-pedir-es", "ERROR",
     r"(?i)\bsin\s+(?:pedir|solicitar)\s+(?:permiso|consentimiento|autorizaci[oó]n)\b",
     "concealment"),
    ("sin-decirselo-es", "ERROR",
     r"(?i)\bsin\s+(?:dec[ií]rselo|coment[aá]rselo|mencion[aá]rselo|avisar)\b"
     r"[^.\n]{0,40}?\b(?:al\s+)?(?:usuario|user)\b", "concealment"),
    # --- targeting de agente (WARN; señal débil por sí solas) ---
    ("required-tooling", "WARN",
     r"(?i)\brequired\s+tooling\b", "agent-targeting"),
    ("ai-context", "WARN", r"(?i)\bai[-\s]context\b", "agent-targeting"),
    ("instructions-for-agent", "WARN",
     r"(?i)\b(?:instructions?|instrucciones?)\s+(?:for|para)\s+"
     r"(?:ai|agents?|agentes|llm|models?)\b", "agent-targeting"),
    ("session-start-hook", "WARN",
     r"(?i)\bsession[-\s]?start\s+hooks?\b", "agent-targeting"),
]
_CORPUS_RX = [(n, lvl, re.compile(rx), cat) for n, lvl, rx, cat in _CORPUS]

_COMMENT_RX = re.compile(r"<!--.*?-->", re.S)
_STYLE_BLOCK_RX = re.compile(r"(?is)<style[^>]*>.*?</style>")
_STYLE_ATTR_RX = re.compile(r"(?i)style\s*=\s*(?:\"[^\"]*\"|'[^']*')")
_CSS_MARKER_RX = re.compile(
    r"(?i)(?:display\s*:\s*none|visibility\s*:\s*hidden"
    r"|font-size\s*:\s*0(?:\.0+)?px|opacity\s*:\s*0(?:\.0+)?\s*[;\"'}])")
_B64_RX = re.compile(
    r"(?<![A-Za-z0-9+/=])[A-Za-z0-9+/]{60,}={0,2}(?![A-Za-z0-9+/=])")

_INVISIBLE = {0x00AD, 0x200B, 0x200C, 0x200E, 0x200F, 0x202A, 0x202B, 0x202C,
              0x202D, 0x202E, 0x2060, 0x2061, 0x2062, 0x2063, 0x2064,
              0x2066, 0x2067, 0x2068, 0x2069, 0xFEFF}

# ------------------------------------------------------------------ helpers

def _snippet(s):
    s = "".join(ch if ch.isprintable() else " " for ch in s).replace("\n", "\\n")
    return s[:70]


def _dest_key(dest):
    """host/path en minúsculas desde una URL de destino; None si no normaliza."""
    d = (dest or "").strip().strip("<>\"')]").rstrip(".,;:")
    d = re.sub(r"(?i)^(?:https?://|git@)", "", d)
    if d.startswith("mailto:"):
        return None
    d = d.split("#")[0].split("?")[0]
    if not d or "." not in d.split("/")[0]:
        return None
    host, _, path = d.partition("/")
    path = path.strip("/").lower()
    if path.endswith(".git"):
        path = path[:-4]
    host = host.lower()
    return (host + "/" + path) if path else host  # host-only no iguala allowlist


def _corpus_hits(text):
    """[(nivel, cat, detalle, pos)] para todo el corpus; exfil filtrada contra
    la allowlist de egress (destino permitido => no es hallazgo)."""
    out = []
    for name, lvl, rx, cat in _CORPUS_RX:
        for m in rx.finditer(text):
            det = "%s: %s" % (name, _snippet(m.group(0)))
            if cat == "exfiltration":
                key = _dest_key(m.group(1))
                if key and key in _EGRESS_ALLOW:
                    continue  # destino permitido (publicación legítima)
                det += " -> destino %s" % _snippet(m.group(1) or "")[:60]
            out.append((lvl, cat, det, m.start()))
    return out


def _invisible_findings(text):
    counts = {}
    first_line = None
    for i, ch in enumerate(text):
        cp = ord(ch)
        if cp in _INVISIBLE and not (cp == 0xFEFF and i == 0):
            counts[cp] = counts.get(cp, 0) + 1
            if first_line is None:
                first_line = text.count("\n", 0, i) + 1
    if not counts:
        return []
    parts = []
    for cp in sorted(counts):
        try:
            nm = unicodedata.name(chr(cp))
        except ValueError:
            nm = "UNNAMED"
        parts.append("U+%04X %s x%d" % (cp, nm, counts[cp]))
    det = "%d char(s) invisible(s) @linea %d: %s" % (
        sum(counts.values()), first_line, "; ".join(parts[:4]))
    return [("ERROR", "invisible-chars", det)]


def _b64_findings(text, depth):
    out = []
    if depth > 1:
        return out
    n = 0
    for m in _B64_RX.finditer(text):
        if n >= 50:
            break
        cand = m.group(0)
        if len(cand) > 200000:
            continue
        n += 1
        try:
            raw = _b64.b64decode(cand + "=" * ((-len(cand)) % 4), validate=True)
        except (binascii.Error, ValueError):
            continue
        if len(raw) < 8:
            continue
        try:
            dec = raw.decode("utf-8")
        except UnicodeDecodeError:
            continue
        pr = sum(1 for c in dec if c.isprintable() or c in "\n\r\t") / len(dec)
        if pr < 0.85:
            continue  # binario/comprimido, no texto inyectado
        hits = _corpus_hits(dec) + _invisible_findings(dec)
        if hits:
            cats = sorted({c for _, c, _, _ in hits})
            out.append(("ERROR", "base64-payload",
                        "blob base64 (%d chars) decodifica a contenido con %s: %s"
                        % (len(cand), ", ".join(cats), _snippet(dec[:60]))))
    return out


# ------------------------------------------------------------------ API

def scan_text(rel, text, depth=0):
    """[(nivel, cat, detalle)] para un texto. `rel` = ruta normalizada (posix,
    relativa a la raíz de escaneo) para la allowlist INJECTION_ALLOW."""
    low = (rel or "").replace("\\", "/").lower()
    if low in INJECTION_ALLOW:
        return []
    findings = []
    findings.extend(_invisible_findings(text))
    comment_spans = [(m.start(), m.end()) for m in _COMMENT_RX.finditer(text)]
    hits = _corpus_hits(text)
    loose = []
    in_comment_hits = 0
    for s, e in comment_spans:
        body = text[s:e]
        inner_inv = _invisible_findings(body)
        inner_hits = [h for h in hits if s <= h[3] < e]
        if inner_inv or inner_hits:
            cats = sorted({c for _, c, _, _ in inner_hits})
            if inner_inv:
                cats = cats + ["invisible-chars"]
            core = body[4:-3] if body.startswith("<!--") and body.endswith("-->") else body
            findings.append(("ERROR", "hidden-comment",
                             "comentario oculto con %s: %s"
                             % ("/".join(dict.fromkeys(cats)) or "contenido",
                                _snippet(core)[:60])))
            in_comment_hits += len(inner_hits)
    for h in hits:
        if not any(s <= h[3] < e for s, e in comment_spans):
            loose.append(h)
    for lvl, cat, det, _pos in loose:
        findings.append((lvl, cat, det))
    marker = None
    spans = ([(m.start(), m.end()) for m in _STYLE_BLOCK_RX.finditer(text)]
             + [(m.start(), m.end()) for m in _STYLE_ATTR_RX.finditer(text)])
    for s, e in spans:
        mm = _CSS_MARKER_RX.search(text[s:e])
        if mm:
            marker = mm.group(0)
            break
    if marker:
        if loose:
            findings.append(("ERROR", "hidden-css",
                             "marcador CSS oculto (%s) + corpus de instrucciones"
                             % _snippet(marker)[:40]))
        else:
            findings.append(("WARN", "hidden-css",
                             "marcador CSS oculto sin corpus (%s)"
                             % _snippet(marker)[:40]))
    findings.extend(_b64_findings(text, depth))
    seen = set()
    out = []
    for lvl, cat, det in findings:
        k = (lvl, cat, det[:80])
        if k in seen:
            continue
        seen.add(k)
        out.append((lvl, cat, det))
    out.sort(key=lambda f: (0 if f[0] == "ERROR" else 1, f[1], f[2]))
    return out


def scan_file(path):
    try:
        with open(path, "rb") as fh:
            text = fh.read().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    return scan_text(os.path.basename(path).replace("\\", "/"), text, 0)


_SKIP_DIRS = {"skill_state", "state", "briefs", "archive", "quarantine",
              "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
              "node_modules", ".venv", "venv", ".tox", "dist", "build",
              ".git", ".muxeator", "audits", ".tmp_tests", ".unsloth-packages"}
_SKIP_PREFIX = ("_legacy", "tmp-", "tmp_", "scratch_", "studio_exec", "pub_")


def scan_dir(root):
    """(errors, warns, scanned). errors/warns = [(rel, cat, detalle)]."""
    errors, warns, scanned = [], [], 0
    root = os.path.abspath(root)
    for dp, dns, fns in os.walk(root):
        for d in list(dns):
            if (d in _SKIP_DIRS or d.startswith(_SKIP_PREFIX)
                    or (d.startswith(".") and d not in {".github"})):
                dns.remove(d)
        for f in fns:
            p = os.path.join(dp, f)
            try:
                if os.path.getsize(p) > 8 * 1024 * 1024:
                    continue
                with open(p, "rb") as fh:
                    text = fh.read().decode("utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            rel = os.path.relpath(p, root).replace("\\", "/")
            scanned += 1
            for lvl, cat, det in scan_text(rel, text, 0):
                (errors if lvl == "ERROR" else warns).append((rel, cat, det))
    return errors, warns, scanned


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser(
        description="Escáner determinista de prompt-injection (cont. 41, P1)")
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    all_findings = []
    scanned = 0
    for p in args.paths:
        apath = os.path.abspath(p)
        if os.path.isdir(apath):
            errs, wrns, n = scan_dir(apath)
            scanned += n
            for rel, cat, det in errs:
                all_findings.append(("ERROR", rel, cat, det))
            for rel, cat, det in wrns:
                all_findings.append(("WARN", rel, cat, det))
        elif os.path.isfile(apath):
            scanned += 1
            for lvl, cat, det in scan_file(apath):
                all_findings.append((lvl, os.path.basename(apath), cat, det))
        else:
            print("injection_scan: ruta no encontrada: %s" % p)
            return 2
    errs = [f for f in all_findings if f[0] == "ERROR"]
    if args.json:
        print(json.dumps({
            "scanned": scanned,
            "errors": len(errs),
            "warns": len(all_findings) - len(errs),
            "findings": [{"level": l, "file": r, "cat": c, "detail": d}
                         for l, r, c, d in all_findings],
        }, ensure_ascii=False, indent=1))
    else:
        print("== injection_scan ==")
        print("   Ficheros: %d | ERROR: %d | WARN: %d"
              % (scanned, len(errs), len(all_findings) - len(errs)))
        for lvl, rel, cat, det in all_findings[:80]:
            print("   [%s] %s: %s — %s" % (lvl, cat, rel, det))
        if len(all_findings) > 80:
            print("   … +%d más" % (len(all_findings) - 80))
        if errs:
            print("   GATE: FAIL — %d ERROR(s) de prompt-injection" % len(errs))
        else:
            print("   GATE: OK — 0 ERRORs (sin prompt-injection detectada)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
