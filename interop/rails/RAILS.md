# Project Rails Base — Sistema de raíles de proyecto

**Versión:** 1.2.0 · **Ubicación canónica:** `~/.agents/interop\rails\`
**Esquema:** `project-rails/1.0`

## Qué es

Conjunto de ficheros "raíles" que todo proyecto de software con agentes debe
tener en su raíz, adaptado a su contexto. Son la base de referencia que se
reutiliza en cualquier proyecto futuro: el despliegue los crea de forma
aditiva (nunca sobrescribe ficheros existentes) y el verificador los audita.

## Ficheros raíles gestionados (14)

| Fichero | Papel |
|---|---|
| PROJECT_CONTEXT_ANCHOR.md | Fuente de verdad del estado; protocolo anti-catástrofe |
| CONTEXT_INDEX.md | Índice rápido de lectura para IA y humanos |
| ARCHITECTURE.md | Capas, flujo de datos, decisiones |
| CONTRIBUTING.md | Entorno, puertas de calidad, convenciones |
| DEPENDENCIES.md | Mapa de dependencias y regla de capas |
| PROJECT_STRUCTURE.md | Esqueleto estructural legible |
| ATTRIBUTION.md | Registro de assets y licencias |
| PROJECT_MAP.md | Mapa legible regenerable desde PROJECT_MAP.json |
| README.md | Porta de entrada del proyecto |
| STATUS_REPORT.md | Estado verificado; nuevas entradas al final |
| LICENSE | Declaración de licencia del proyecto (vía `.rails/config.json` -> `license`) |
| CHANGELOG.md | Historial de cambios, formato Keep a Changelog 1.1.0 |
| .editorconfig | Normalización de editor (espacios, codificación, fin de línea) |
| .gitignore | Patrones estándar de exclusión bajo control de versiones |

PROJECT_CONTEXT_ANCHOR.json / .sha256 / .bak los gestiona el generador de ancla
del proyecto (scripts/update_context_anchor.py en Muxeator); `verify` los
audita sin tocarlos.

## CLI

```
python ~/.agents/interop\rails\rails.py deploy --project <ruta>
python ~/.agents/interop\rails\rails.py verify --project <ruta>
python ~/.agents/interop\rails\rails.py map    --project <ruta>
```

- `deploy`: crea los ficheros faltantes desde plantillas. Aditivo por diseño:
  lo existente se conserva y se reporta. `--force` sobrescribe (uso excepcional).
- `verify`: existencia + integridad del ancla (.md vs .sha256 vs .json) +
  frescura de PROJECT_MAP.md. Sale 1 si hay problemas.
- `map`: regenera PROJECT_MAP.md desde PROJECT_MAP.json (aditivo, marcado auto).

## Adaptación

`.rails/config.json` del proyecto guarda metadatos (proyecto, stack, entry
point, autor, licencia, idiomas). Las plantillas sustituyen
`{{NOMBRE_PROYECTO}}`, `{{STACK}}`, `{{ENTRY_POINT}}`, `{{AUTOR}}`,
`{{LICENCIA}}`, `{{IDIOMAS}}`, `{{FECHA}}`, `{{RAILS_VERSION}}`.
`.rails/manifest.json` registra qué ficheros vienen de la base, para distinguir
edición manual de despliegue.

## Higiene del espacio de trabajo (hygiene.py)

- `report` audita el layout (raíles, entradas no estándar, dirs estándar de skill_state) e inventario de scratch.
- `sweep` cuarentena scratch **antigua** (más de `max_age_days`, defecto 7) hacia `skill_state/quarantine/<batch>/` con `manifest.json`. Nunca borra sin retorno; `--dry-run` es el defecto, `--apply` ejecuta.
- `restore --latest` devuelve los ficheros a su ruta original; `purge` borra cuarentenas más antiguas que `quarantine_retention_days` (30) con evento.
- Automático: `ensure.py` ejecuta `sweep --apply` en cada despliegue (opt-out `--no-hygiene`).
- Config por proyecto: `hygiene.json` en la raíz (merge sobre defaults: `scratch_patterns`, `sweep_dirs`, `protect`, `allowed_roots`, edades).
- Eventos JSONL: `hygiene_sweep`, `hygiene_restore`, `hygiene_purge` en `skill_state/events/events.jsonl`.

## `skill_state/` (reservado por contrato, no por railes)

Los subdirectorios que `install.py` crea dentro de `skill_state/` están
definidos en `CONTRACT.md` §1 y se quedan **reservados** hasta que los
escriba el primer módulo que los necesita:

| Subdirectorio | Escritor previsto | Estado actual |
|---|---|---|
| `events/` | todas las skills (JSONL append-only) | activo (`events.jsonl`) |
| `quarantine/` | `hygiene.py` (cuarentena reversible) | activo (batches con `manifest.json`) |
| `audits/` | QA-Guard (§7.7) / mipa (§M12) | vacío — primera auditoría de skill |
| `artifacts/` | skills (almacén content-addressed) | activo (escribe QA/UI al producir artefactos) |
| `profiles/<name>.md` | `install.py --profile` (opcional) | vacío — opcional |
| `locks/` | skills (bloques cooperativos, timeout 24 h) | vacío — primero que lo use |

Regla: un directorio vacío de `skill_state/` **no es un hallazgo**; es estado
reservado. No se borra ni se purga (está en la lista `protect` de `hygiene.py`).

## Principios

1. **Aditivo**: nunca sobrescribe sin `--force`; el usuario decide.
2. **Idempotente**: re-ejecutar deploy no cambia nada si ya existe.
3. **Verificable**: verify devuelve exit code 0/1 con problema concreto.
4. **No destruye**: no elimina ficheros; los backups (.bak) se conservan.
5. **Integrable y automático**: `ensure.py` audita y despliega aditivo los raíles
   POR DEFECTO si faltan, están parciales o corruptos (decisión del usuario
   2026-12-08). Opt-out: `--no-rails`. `--rails` se admite por compatibilidad.
   Probado E2E: nuevo proyecto → REPARADO; parcial (fichero borrado) → reparado;
   re-ejecución → OK; Muxeator → OK.

## Relación con el resto del sistema

- `interop/CONTRACT.md` (v2.1): los raíles no sustituyen al contrato; viven
  junto a él.
- `interop/agentsmd.py`: AGENTS.md ya tiene despliegue propio; los raíles
  completán el juego de ficheros de contexto del proyecto.
- Muxeator (proyecto sandbox) es la primera implementación de referencia.
