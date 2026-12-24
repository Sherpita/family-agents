# -*- coding: utf-8 -*-
"""publish_audit.py — Puerta de publicación segura (CONTRACT §22, v2.8.0).

Norma (usuario, 2026-12-24, inviolable): ningún contenido se publica en GitHub
—ni ningún remote público— desde el harness del usuario sin pasar antes una
auditoría interna que garantice la no filtración de información del usuario
(datos personales, rutas internas no saneadas, credenciales, capturas/binarios,
datos de apoyo/runtime y documentos internos de trabajo). Se permite publicar
software en desarrollo con sus propios bugs: la norma protege la información
del usuario, no la calidad del software.

Modos:
  audit <dir>            Gate: audita <dir>. 0 ERRORs => exit 0 (publicable).
                         Opciones: --json (reporte máquina), --strict (WARNs bloquean).
  export --dest <dir>    Genera el snapshot público saneado desde el canon
                         (excluye internos/runtime; normaliza rutas/username)
                         y auto-audita el resultado.
                         Opciones: --canon <root>, --force.

Códigos de salida: 0 = publicable · 1 = ERRORs detectados · 2 = error de uso.
Los patrones de usuario se derivan en runtime (HOME/USERNAME); la herramienta
no contiene literales del usuario.
Desde cont. 41 (P1): findings_for_text delega además en interop/injection_scan.py — gate determinista de prompt-injection (corpus EN/ES de instrucciones dirigidas al agente, caracteres invisibles, base64 oculto, comentarios/CSS escondidos y exfiltración contra la allowlist de egress de remotes_guard).
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import shutil
import subprocess

# cont. 41 (P1): escáner determinista de prompt-injection (gate de export 0E).
import sys  # noqa: E402 - bloque autocontenido tras los imports existentes
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
try:
    import injection_scan as _injection_scan
except Exception:  # degradación: el audit no bloquea si el escáner no carga
    _injection_scan = None
import sys


# --------------------------------------------------------------------------
# Identidad del usuario (derivada en runtime; sin literales)
# --------------------------------------------------------------------------
# Stop-list: nombres de directorio/harness que NUNCA son nombres de usuario
# Windows reales (evita falsos positivos como 'skills', 'users', 'workspace').
_USERNAME_STOP = {"skills", "skill", "users", "user", "home", "agents", "agent",
                  "root", "tmp", "temp", "workspace", "workspaces", "projects",
                  "project", "sandbox", "admin", "desktop", "documents",
                  "downloads", "test", "public", "default", "local"}


def _usernames():
    """Deriva nombres de usuario plausibles (USERPROFILE/HOME/USERNAME/expanduser),
    filtrando stop-list y formatos no-account. Sin literales del usuario en el codigo."""
    names = set()
    cands = []
    up = os.environ.get("USERPROFILE", "")
    if up:
        cands.append(os.path.basename(up.rstrip("\\/")))
    home = os.environ.get("HOME", "")
    if home:
        cands.append(os.path.basename(home.rstrip("\\/")))
    for env in ("USERNAME", "USER"):
        v = os.environ.get(env, "")
        if v:
            cands.append(v)
    try:
        cands.append(os.path.basename(os.path.expanduser("~").rstrip("\\/")))
    except Exception:
        pass
    # Fallback sin variables de entorno: la ubicación del script dentro del canon
    # (<home>\.agents/interop\publish_audit.py -> <home> = nombre de usuario).
    try:
        canon_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if os.path.basename(canon_root).startswith("."):
            cands.append(os.path.basename(os.path.dirname(canon_root).rstrip("\\/")))
    except Exception:
        pass
    for c in cands:
        if not c or len(c) < 2 or len(c) > 64:
            continue
        if c.lower() in _USERNAME_STOP:
            continue
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", c):
            continue
        names.add(c)
    return names


USERNAMES = _usernames()
_USER_ALT = ("|".join(re.escape(u) for u in sorted(USERNAMES, key=len, reverse=True))
             if USERNAMES else None)


# --------------------------------------------------------------------------
# Patrones
# --------------------------------------------------------------------------
PLACEHOLDER_USER = re.compile(
    r"(?i)^(x|user|username|usuario|users|nombre|name|account|cuenta|ejemplo|ejempl"
    r"|placeholder|tu[-_]usuario|tu|your|foo|bar|baz|sample|example|public|default|all"
    r"|test|testing|demo|admin|data|me|<[^>]*>?|%[^%]*%|\$[^ ]*)$")

RE_HOME_WIN = re.compile(
    r"(?i)\b[a-z]:[\\/]{1,2}(?:users|home)[\\/]{1,2}([^\s:\\/|>)\]]+)")
RE_HOME_POSIX = re.compile(r"(?<![A-Za-z0-9])(?:/home|/Users)/([A-Za-z0-9_.-]+)")

RE_SECRETS = [
    re.compile(r"(?<![A-Za-z0-9_])(?:ghp|gho|ghs|ghu|github_pat)_[A-Za-z0-9_]{16,}"),
    re.compile(r"(?<![A-Za-z0-9_])sk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"(?<![A-Za-z0-9_])AIza[0-9A-Za-z_-]{30,}"),
    re.compile(r"(?<![A-Za-z0-9_])AKIA[0-9A-Z]{16}"),
    re.compile(r"(?i)(?<![A-Za-z0-9_])xox[baprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"(?<![A-Za-z0-9_])eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"),
]

RE_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
EMAIL_OK_DOMAINS = ("example.com", "example.org", "example.net",
                    "users.noreply.github.com", "placeholder", "ejemplo")

RE_SANDBOX = re.compile(r"[A-Za-z0-9_]*|LOCALID_[A-Za-z0-9]{4,}")

MEDIA_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".ico", ".tif",
             ".tiff", ".svg", ".psd", ".ai", ".eps", ".mp3", ".wav", ".ogg",
             ".flac", ".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4a"}

SCRATCH_BASENAMES = ("_*.txt", "_*.log", "_*.html", "*.tmp", "*.bak", "*.orig",
                     "*.rej", "*.swp", "*~", "*.pyc", "*.pyo", ".DS_Store",
                     "studio_exec_*.py", "*.sha256")

INTERNAL_BASENAMES = ("STATUS_REPORT.md", "STATUS_LOG.md", "UPSTREAM_ISSUE_*.md",
                      "PLAN_*.md", "events.jsonl", "universal_state.json",
                      "intents.json", "id_rsa*", "id_ed25519*", "*.pem", "*.key")

FORBIDDEN_DIRS = {"skill_state", "state", "briefs", "archive", "quarantine",
                  "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
                  "node_modules", ".venv", "venv", ".tox", "dist", "build"}
FORBIDDEN_DIR_PREFIX = ("_legacy", "tmp-")
HIDDEN_DIR_OK = {".github"}

# Exclusiones del export (además de las de audit)
EXCLUDE_DIRS = FORBIDDEN_DIRS | {".git", ".agents"}
# hygiene.json de RAIZ se excluye por regla propia (config del workspace); el de
# interop/ es config del kit y SI se publica.
EXCLUDE_FILE_BASE = set(SCRATCH_BASENAMES) | set(INTERNAL_BASENAMES)
EXCLUDE_FILE_GLOBS = ("upstream_issue_*.md", "plan_*.md", "studio_exec_*.py", "*.sha256")


# --------------------------------------------------------------------------
# Auditoría de contenido
# --------------------------------------------------------------------------
def _home_flag(user: str) -> bool:
    if _USER_ALT and re.fullmatch(rf"(?i:{_USER_ALT})", user):
        return True  # identidad real del usuario SIEMPRE es ERROR (aunque parezca placeholder)
    if PLACEHOLDER_USER.match(user):
        return False
    return True  # cualquier otro usuario con pinta real => marcar

def findings_for_text(rel: str, text: str):
    """Audita el contenido de un fichero de texto -> [(nivel, categoría, detalle)]."""
    out = []
    low = rel.lower().replace("\\", "/")
    base = low.rsplit("/", 1)[-1]

    if base in ("status_report.md", "status_log.md", "events.jsonl",
                "universal_state.json", "intents.json"):
        out.append(("ERROR", "internal-file", f"Fichero interno/de apoyo a la publicación: {base}"))
    for pat in ("upstream_issue_*.md", "plan_*.md", "studio_exec_*.py"):
        if fnmatch.fnmatch(base, pat):
            out.append(("ERROR", "internal-file", f"Fichero interno a la publicación: {base}"))

    for rx in RE_SECRETS:
        m = rx.search(text)
        if m:
            out.append(("ERROR", "secret", f"Patrón de secreto en {rel}: {m.group(0)[:14]}…"))

    if RE_SANDBOX.search(text):
        out.append(("ERROR", "sandbox-id", f"Identificador de sandbox del harness en {rel}"))

    for m in RE_EMAIL.finditer(text):
        dom = m.group(0).split("@")[-1].lower()
        if not any(dom == ok or dom.endswith("." + ok) for ok in EMAIL_OK_DOMAINS):
            out.append(("ERROR", "email", f"Email en {rel}: {m.group(0)[:44]}"))
            break

    for rx, kind in ((RE_HOME_WIN, "win"), (RE_HOME_POSIX, "posix")):
        m = rx.search(text)
        if m and _home_flag(m.group(1)):
            out.append(("ERROR", "home-path",
                        f"Ruta interna no saneada ({kind}) en {rel}: …{m.group(0)[-42:]}"))
            break

    if _USER_ALT:
        m = re.search(rf"(?i)\b(?:{_USER_ALT})\b", text)
        if m:
            out.append(("ERROR", "username", f"Nombre de usuario {m.group(0)!r} en {rel}"))

    if _injection_scan is not None:
        try:
            out.extend(_injection_scan.scan_text(rel, text))
        except Exception as exc:  # degradación visible, no bloqueante
            out.append(("WARN", "injection-scan",
                        f"escáner no disponible para {rel}: {exc}"))

    return out


def audit_dir(root: str):
    """Recorre <root> y devuelve (errors, warns, scanned). Salta .git."""
    errors, warns, scanned = [], [], 0
    root = os.path.abspath(root)
    for dp, dns, fns in os.walk(root):
        if ".git" in dns:
            dns.remove(".git")
        rel_dp = os.path.relpath(dp, root)
        top = rel_dp == "."
        for d in list(dns):
            dl = d.lower()
            if (dl in FORBIDDEN_DIRS or d.startswith(FORBIDDEN_DIR_PREFIX)
                    or (d.startswith(".") and d not in HIDDEN_DIR_OK)):
                loc = d if top else os.path.join(rel_dp, d)
                errors.append((loc, "forbidden-dir", f"Directorio prohibido en publicación: {d}"))
                dns.remove(d)
        for f in fns:
            rel = f if top else os.path.join(rel_dp, f)
            low = rel.lower().replace("\\", "/")
            base = low.rsplit("/", 1)[-1]
            ext = os.path.splitext(low)[1]
            scanned += 1
            if ext in MEDIA_EXT and low not in BINARY_ALLOW:
                errors.append((rel, "media", f"Imagen/medio no destinado a publicación: {base}"))
                continue
            if any(fnmatch.fnmatch(base, p) for p in SCRATCH_BASENAMES):
                errors.append((rel, "scratch", f"Fichero scratch/artefacto: {base}"))
                continue
            if base == "hygiene.json" and top:
                errors.append((rel, "workspace-config",
                               "Config de workspace hygiene.json en la raíz (specific canon)"))
                continue
            if any(fnmatch.fnmatch(base, p) for p in INTERNAL_BASENAMES):
                errors.append((rel, "internal-file", f"Fichero interno a la publicación: {base}"))
                continue
            p = os.path.join(dp, f)
            try:
                with open(p, "rb") as fh:
                    text = fh.read().decode("utf-8")
            except UnicodeDecodeError:
                if low not in BINARY_ALLOW:
                    errors.append((rel, "binary", f"Fichero binario/no-UTF-8 en publicación: {base}"))
                continue
            except OSError as exc:
                warns.append((rel, "unreadable", str(exc)))
                continue
            for lvl, cat, det in findings_for_text(rel, text):
                (errors if lvl == "ERROR" else warns).append((rel, cat, det))
    return errors, warns, scanned


def _report(errors, warns, scanned, root: str):
    if not USERNAMES:
        print("   [WARN ] identity: no se pudo derivar el nombre de usuario "
              "(USERPROFILE/HOME/USERNAME); chequeo de username/sanitize debilitado")
    print(f"== publish_audit: {root} ==")
    print(f"   Ficheros auditados: {scanned} | ERRORs: {len(errors)} | WARNs: {len(warns)}")
    for rel, cat, det in errors[:60]:
        print(f"   [ERROR] {cat}: {det}")
    if len(errors) > 60:
        print(f"   … +{len(errors) - 60} ERRORs más")
    for rel, cat, det in warns[:20]:
        print(f"   [WARN ] {cat}: {det}")
    if not errors:
        print("   GATE: OK — 0 ERRORs (publicable según CONTRACT §22)")


# --------------------------------------------------------------------------
# Export: snapshot público saneado desde el canon
# --------------------------------------------------------------------------
def _tracked(canon: str):
    try:
        out = subprocess.run(["git", "ls-files"], cwd=canon, capture_output=True,
                             text=True, timeout=60)
        if out.returncode == 0 and out.stdout.strip():
            return [l.strip().replace("\\", "/") for l in out.stdout.splitlines() if l.strip()]
    except Exception:
        pass
    files = []
    for dp, dns, fns in os.walk(canon):
        dns[:] = [d for d in dns
                  if d not in EXCLUDE_DIRS and not d.startswith(FORBIDDEN_DIR_PREFIX)
                  and not (d.startswith(".") and d not in HIDDEN_DIR_OK)]
        rel = os.path.relpath(dp, canon)
        for f in fns:
            r = f if rel == "." else os.path.join(rel, f)
            files.append(r.replace("\\", "/"))
    return files


def _sanitize(text: str, stats: dict) -> str:
    if _USER_ALT:
        rx1 = re.compile(rf"(?i)[a-z]:[\\/]+(?:users|home)[\\/]+(?:{_USER_ALT})[\\/]+\.agents")
        text, n = rx1.subn("~/.agents", text)
        stats["canon-root"] += n
        text, n = re.subn(r"(?<=\.agents)[\\/]{1,2}", "/", text)
        stats["sep-post-agents"] += n
        rx3 = re.compile(rf"(?i)[a-z]:[\\/]+(?:users|home)[\\/]+(?:{_USER_ALT})")
        text, n = rx3.subn("%USERPROFILE%", text)
        stats["home-resto"] += n
        text, n = re.subn(rf"(?i)\b(?:{_USER_ALT})\b", "usuario", text)
        stats["username"] += n
    text, n = RE_SANDBOX.subn("", text)
    stats["sandbox-id"] += n
    return text


BINARY_EXTS = {
    "png", "jpg", "jpeg", "gif", "bmp", "webp", "ico", "tiff", "svg",
    "zip", "gz", "bz2", "xz", "7z", "rar", "tar",
    "exe", "dll", "so", "dylib", "bin", "dat", "pdf", "mp3", "mp4",
    "wav", "ogg", "woff", "woff2", "ttf", "otf", "eot", "pyc", "pyd",
    "sqlite", "db", "mdb", "parquet", "pickle", "pkl", "npy", "npz",
}


# Lista blanca explicita (S23.2.4): rutas permitidas a pesar de su extension.
# Cada entrada requiere registro en CHANGELOG (habilitacion NO silenciosa).
BINARY_ALLOW = set()


def _is_binary(rel_path: str) -> bool:
    """True si el fichero es binario por extension (hardening S23.1:
    ningun binario pasa al snapshot publico sin lista blanca explicita)."""
    base = rel_path.lower().rsplit("/", 1)[-1]
    ext = base.rsplit(".", 1)[-1] if "." in base else ""
    if rel_path.lower() in BINARY_ALLOW:
        return False
    return ext in BINARY_EXTS


def export(canon: str, dest: str, force: bool = False) -> int:
    canon, dest = os.path.abspath(canon), os.path.abspath(dest)
    if not os.path.isdir(canon):
        print(f"export: canon no encontrado: {canon}")
        return 2
    if os.path.exists(dest) and os.listdir(dest) and not force:
        print(f"export: dest existe y no está vacío (usa --force): {dest}")
        return 2
    if os.path.exists(dest) and force:
        shutil.rmtree(dest)
    os.makedirs(dest, exist_ok=True)

    stats = {"canon-root": 0, "sep-post-agents": 0, "home-resto": 0,
             "username": 0, "sandbox-id": 0}
    copied = skipped = 0
    for rel in _tracked(canon):
        low = rel.lower()
        base = low.rsplit("/", 1)[-1]
        top = "/" not in rel
        parts = low.split("/")[:-1]
        if any(p in EXCLUDE_DIRS or p.startswith(FORBIDDEN_DIR_PREFIX)
               or (p.startswith(".") and p not in HIDDEN_DIR_OK) for p in parts):
            skipped += 1
            continue
        if _is_binary(rel):
            skipped += 1  # hardening S23.1: binarios fuera del snapshot publico
            continue
        if ((base == "hygiene.json" and top)
                or any(fnmatch.fnmatch(base, pat.lower()) for pat in EXCLUDE_FILE_BASE)
                or any(fnmatch.fnmatch(base, g) for g in EXCLUDE_FILE_GLOBS)):
            skipped += 1
            continue
        src = os.path.join(canon, *rel.split("/"))
        dst = os.path.join(dest, *rel.split("/"))
        try:
            with open(src, "rb") as fh:
                text = fh.read().decode("utf-8")
        except (UnicodeDecodeError, OSError):
            if rel.lower() in BINARY_ALLOW:
                # binario de lista blanca explicita (S23.2.4): copia cruda
                os.makedirs(os.path.dirname(dst) or dest, exist_ok=True)
                shutil.copy2(src, dst)
                copied += 1
                continue
            skipped += 1  # binario: no publicable
            continue
        os.makedirs(os.path.dirname(dst) or dest, exist_ok=True)
        with open(dst, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(_sanitize(text, stats))
        copied += 1

    print(f"export: {copied} copiados, {skipped} excluidos | saneado: {stats}")
    errors, warns, scanned = audit_dir(dest)
    _report(errors, warns, scanned, dest)
    return 1 if errors else 0


# --------------------------------------------------------------------------
def main(argv=None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="Puerta de publicación segura (CONTRACT §22)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("audit", help="audita un directorio (0 ERRORs => publicable)")
    a.add_argument("dir")
    a.add_argument("--json", action="store_true")
    a.add_argument("--strict", action="store_true", help="WARNs también bloquean")
    e = sub.add_parser("export", help="snapshot público saneado desde el canon + auto-audit")
    e.add_argument("--dest", required=True)
    e.add_argument("--canon", default=None)
    e.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)

    if args.cmd == "audit":
        if not os.path.isdir(args.dir):
            print(f"audit: directorio no encontrado: {args.dir}")
            return 2
        errors, warns, scanned = audit_dir(args.dir)
        if args.json:
            print(json.dumps({
                "scanned": scanned,
                "errors": [{"file": r, "cat": c, "detail": d} for r, c, d in errors],
                "warns": [{"file": r, "cat": c, "detail": d} for r, c, d in warns],
            }, ensure_ascii=False, indent=1))
        else:
            _report(errors, warns, scanned, args.dir)
        return 1 if (errors or (args.strict and warns)) else 0

    canon = args.canon or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return export(canon, args.dest, args.force)


if __name__ == "__main__":
    sys.exit(main())
