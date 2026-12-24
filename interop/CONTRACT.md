# Shared Interop Contract (CANONICAL) — v2.11.0

Canonical: `~/.agents/interop\CONTRACT.md`
This file is the ONLY source of truth for agent-skill interoperability across all projects.
Any local copy (e.g. `shared_contract.md` v1 in mipa or qa-guard) is FROZEN LEGACY:
read it for history, but the canonical file wins. Drift is detected by hash (see §8).

## 0. Principles
1. **Project-agnostic**: the contract governs ANY project using agent skills; project-specific
   rules live in *profiles* (§4), not in the contract itself.
2. **Event-sourced context**: skills communicate through an append-only event log, never by
   rewriting each other's state.
3. **Hash memory**: an artifact is re-iterated ONLY when its SHA256 changes.
4. **Provenance**: evidence must carry source (research citation) or be reproducible (script+hash).
5. **Cache-first**: every incoming skill checks the log/artifacts before regenerating anything.
6. **SOC gates** (evidence → done) (§7) are universal: same format for every skill.
7. **Idempotent deployment**: `install.py` is safe to re-run on any new or existing project.

## 1. Per-project state layout (`<project>/skill_state/`)
```
skill_state/
├── interop_state.json      # universal-state/2.1 (zones core/mipa/qa/buscatron/skills/project)
├── CONTRACT_POINTER.txt    # canonical file + SHA256 + version (written by install.py)
├── events/*.jsonl          # append-only, one event per line
├── audits/*.jsonl          # per-skill audit lines (QA §7.7 / mipa §M12 compatible)
├── artifacts/<sha256[:16]>.<ext>   # content-addressed artifact store
├── profiles/<name>.md      # OPTIONAL per-project profile addenda (§4)
├── skill_pointers/         # per-skill pointers (v2.3 §15; schema.skill-pointer.v1.json)
└── locks/                  # cooperative lock files, timeout 24h, self-healing
```
Events and audits are JSONL; one event per line; atomic writes (temp+rename).

## 2. universal-state/2.2 schema
Same zones as v2.0 (carried forward, no breaking change):
`core`, `mipa`, `qa`, `buscatron`, `skills`, `project`, plus:
- `project_profiles`: registry of optional profile files, each with `exists`, `hash`, `updated`.
- `interop`: `{version, last_event_id, open_findings, open_conflicts, last_sync}`.

New in v2.2 (additive, no breaking change):
- `ui`: zona de trabajo de `ui-ux-pro-max` para artefactos de diseño/visuales
  (`design_system`, `active_artifact`, `last_visual_check`). Los hallazgos visuales
  siguen registrándose en `qa.open_findings_ui` (zona `qa`) para no duplicar estado;
  la zona `ui` marca qué artefacto visual está activo y cuándo se auditó por última vez.

## 3. Event model
```json
{"id":"e-YYYYMMDD-NNN","ts":"ISO8601","from":"skill|agent","to":"skill|agent","intent":"...","status":"ok|warn|fail","evidence":[{"type":"script|citation|visual","ref":"...","hash":"..."}],"artifact_ref":"...","artifacts":{"name":{"sha256":"..."}},"gates":{"soc1":{"pass":true,"detail":"..."}},"findings":[{"id":"f-...","severity":"0-3","status":"open|closed"}],"next":"...","attempt":1,"cache_hit":false}
```
- `attempt`: retry counter (resilience: timeout → retry up to 3, then log `conflict`).
- `conflict`: two skills touched the same artifact/profile → log it; last-writer-wins with
  `prev_sha256` recorded; the loser re-checks cache (`cache_hit`) before redoing work.

## 4. Profiles (project-specific, optional)
A profile is a short markdown addendum registered in `project_profiles`. It may pin tool
versions, gate strictness, or domain notes (e.g. Muxeator). The contract itself never
references a project. Frozen v1 profile (`shared_contract.md` §3) = Muxeator; migrate with
`contract.py migrate-v1-v2 --project <path>`.

## 5. Handoffs
`research→mipa→uiux→qa`, and rework `qa→mipa→uiux`. Payload = event with `to` + minimal
`intent` + `artifact_ref`. Enrutado de seguridad: las consultas y los hallazgos de
seguridad se enrutan a `security-audit`, dueño único del dominio (§19). Cache-first rule: if `artifact_ref` hash matches the log, the
target skill consumes the cached artifact and emits `status:ok, cache_hit:true` — no
regeneration, no re-iteration.

## 6. Locks & timeouts
Acquire `locks/<resource>.lock` (JSON: owner, pid, until). Timeout 24h auto-release.
Destructive design/state writes require the lock; read-only event appends never lock.

## 7. SOC gates
- SOC-1 evidence→done: reproducible artifact + executed verification + findings closed.
- SOC-2 findings→closed: `finding→id` referenced by a fix event.
- SOC-3 no silent rollback: every state write leaves a `prev_sha256` trail in events.

## 8. Pointers & drift detection
Each skill's SKILL.md carries a pointer block to this canonical file with SHA256.
`verify.py` recomputes hashes: mismatch = skills are out of sync → stop and re-install.

- **Ritual de bump (obligatorio tras cualquier cambio de este fichero)**: ejecutar
  `python interop/hooks.py sync-sha`, que re-sincroniza los pins de SHA256 en los dos
  formatos que usan las SKILL.md: pin en línea `- SHA256 CONTRACT.md: `<hash>`` y pin
  inline `(SHA256 `<hash>`)` en líneas que mencionen CONTRACT.md. El sync-sha NO toca las
  referencias de versión (vX.Y.Z): actualizarlas a mano en cada SKILL.md y, si la skill
  tiene `version`, bump PATCH (§18). Después: `skill_audit.py` (0 hallazgos interop por
  skill) y grep de los hashes obsoletos (debe dar 0). Un puntero obsoleto es un bug de
  routing: las skills se desincronizan del canon sin que ningún gate lo detecte.

## 9. Layer boundaries (no duplication with existing pieces)
- `buscatron-research/contract.py` (M23/M25) = MCP **capability** schema layer → kept,
  complements this contract (capability discovery, not orchestration state).
- `mipa/universal_state.json` = the state file instance → unchanged location; v2.1 is a superset.
- Frozen legacy copies: `mipa/docs/interop/shared_contract.md` (v1) and byte-copies in
  qa-guard → frozen; canonical supersedes.

## 10. Files
| File | Role |
|---|---|
| CONTRACT.md | canonical contract (this file) |
| contract.py | single implementation: state I/O, events, hashes, gates, locks, migrate |
| install.py | deploy contract into any project (idempotent) |
| verify.py | hash + schema + drift check |
| schema.universal-state.v2.2.json | JSON schema (v2.2, incluye zona `ui`) |
| schema.universal-state.v2.1.json | JSON schema (v2.1, legacy) |
| schema.skill-pointer.v1.json | JSON schema del puntero por skill (v2.3 §15) |
| PLAN_context_cycles_2026-12-10.md | plan de gobierno que originó v2.3.0 (referencia, no canon) |

## 11. Política AGENTS.md (v2.1)

`AGENTS.md` es el contrato operativo del proyecto con los agentes. El kit lo gestiona como artefacto de primera clase:

- **11.1 Esquema base.** La referencia de esquema es el `AGENTS.md` de Muxeator (house rules, layout del repo, never-destroy, gates de calidad, clean room, convenciones de código, sistema de agentes). Nuevos proyectos lo reciben adaptado vía `agentsmd.py`.
- **11.2 Detección de ineficiencias.** `agentsmd.py scan <project>` evalúa: secciones requeridas ausentes, puntero de contrato obsoleto, ausencia de comandos de build/test, y registros de ideas fuera de alcance (que deben vivir en AGENTS.md, no solo en memoria de la sesión).
- **11.3 Creación y ampliación dinámicas.** `agentsmd.py ensure <project>` crea el fichero desde plantilla si falta; si existe, SOLO propone secciones nuevas. Nunca reescribe ni borra contenido existente. Las propuestas se depositan en `.agents/proposals\AGENTS.md.proposed`.
- **11.4 Validación del usuario.** Todo cambio en `AGENTS.md` es propuesta, nunca aplicación automática. El usuario aprueba o rechaza; solo la aprobación dispara la aplicación. `--apply` explícito es obligatorio para escribir.
- **11.5 Crecimiento con el proyecto.** Las skills proponen adiciones conforme aprenden del proyecto (nuevos gates, comandos, reglas), vía 11.3.

## 12. Despliegue automático (v2.1)

- **12.1 Punto único de entrada.** Las skills invocan `python ~/.agents/interop\ensure.py <project>` antes de cualquier trabajo de interoperabilidad. No invocan `install.py`/`verify.py` por separado.
- **12.2 Semántica.** `ensure.py` ejecuta: verify → si falta el kit, está parcial (ficheros requeridos ausentes) o el puntero está corrupto → repara/re-instala idempotente sin destruir datos → `agentsmd.py ensure` (propuesta si el proyecto ya tiene AGENTS.md) → re-verify.
- **12.3 Notificación obligatoria.** `ensure.py` imprime siempre un resumen con la acción (`DEPLOY` / `REPAIR` / `NO-CHANGE`), lo creado/reparado, y lo pendiente de decisión del usuario (p.ej. propuesta de AGENTS.md).
- **12.4 Idempotencia.** Re-ejecutar `ensure.py` sobre un proyecto sano produce `NO-CHANGE` sin tocar nada.


## 14. Workflow estandar de contexto (v2.3.0)

Ciclo universal que rige TODOS los proyectos con skills (las particularidades viven
en perfiles §4, nunca en copias del workflow):

`ENTRY -> PLAN -> WORK -> SNAPSHOT -> RECOVERY`

| Paso | Que | Presupuesto |
|---|---|---|
| ENTRY | Reenganche determinista: card de estado + hallazgos abiertos + proximo paso + presupuesto. | lectura total < 10 KB |
| PLAN | 1 item de Remaining Work, <= 5 ficheros analizados, plan declarado antes de editar. | — |
| WORK | Ediciones + verificacion via gates (§7); presupuesto (§16). | — |
| SNAPSHOT | Card actualizado + 1 linea de log por sesion (atomico, temp+rename). | <= 1 KB/snap |
| RECOVERY | Reconstruccion desde event-log + artefactos (§1) + git. El ancla es proyeccion, nunca autoridad. | — |

### Memoria por capas
- **HOT**: card ligera <= 2 KB, leida cada sesion. Es proyeccion de COLD.
- **WARM**: modulos de estado indexados por hash, carga bajo demanda (pasada rapida sin colapso de contexto).
- **COLD**: event-log + artefactos content-addressed + git. Fuente de verdad.
- **Rollback separado**: git = codigo; store de artefactos = estado de specs. No se mezclan.

## 15. Merge de specs (v2.3.0) + punteros por skill

Politica de sincronizacion canon -> proyecto en tres vias (canon, version aplicada
localmente, adaptacion local = perfiles §4):

- **Canon-gana**: lineas compartidas sin conflicto, la canon manda.
- **Aditivo sin conflicto**: auto-fusion (secciones/zones nuevas, renovaciones de politica).
- **Conflicto**: NUNCA auto-resuelve. Va a `open_findings` + evento `conflict`; decide una persona.
- Todo merge deja rastro `prev_sha256` (SOC-3).

Cada skill se referencia con un puntero por proyecto en `skill_state/skill_pointers/<skill>.json`,
validado contra `schema.skill-pointer.v1.json`. El puntero registra: canon (path + SHA256 + version),
estado aplicado, hook (§17), diff de perfiles y conflictos abiertos.

## 16. Presupuesto de contexto (v2.3.0)

| Recurso | Objetivo | Duro (gate) |
|---|---|---|
| Card de estado (STATUS_REPORT.md / ancla ligera) | <= 2 KB | <= 4 KB |
| AGENTS.md | <= 15 KB | <= 25 KB |
| Entrada por sesion en log | 1 linea + ref. | — |
| Log de sesion (rotacion) | <= 200 KB | retencion ~90 dias, archive |

- Un fichero nuevo de estado requiere decision de capa (§14) antes de existir.
- La canon crece; los proyectos permanecen finos. Preservar esto es preservar el re-enganche barato.
- La rotación del log la implementa `archive.py` (kit): entradas > retención
  o que excedan presupuesto se mueven a `docs/history/archive/` (TRIAL/APPLY,
  idempotente, sin pérdida; las secciones sin fecha se conservan).

## 17. Hook de arranque de skills (v2.3.0)

- Bloque marcador `<!-- interop-bootstrap -->` al inicio de cada SKILL.md.
- `ensure.py --apply-hooks` inyecta y repara idempotentemente; la redaccion es canon
  y se ejecuta en ENTRY (§14).
- Las skills se mejoran por su mantenedor; el hook sobrevive a cualquier edicion de SKILL.md.

## 18. Versionado de skills (v2.4.0)

Cada skill canónica de `skills/` lleva `version: x.y.z` (semver) en el frontmatter de su
SKILL.md. Reglas:

- **Bump**: PATCH (0.x.y) para ajustes; MINOR (x.y.0) para cambios de comportamiento/additivo;
  MAJOR (x.y.z → x+1.0.0) solo si rompe interop con otros skills/proyectos.
- **Kit**: cambios del canon (tools, CONTRACT, rails, skills) se registran en
  `interop/CHANGELOG.md` y se etiquetan en git como `canon-vX.Y.Z`.
- **Escalar**: un proyecto nuevo se despliega con el canon actual (tag o commit pin como
  punto de retorno); proyectos existentes detectan drift por SHA256 (§8) y `ensure.py`
  re-sincroniza sombras.
- **Corregir**: revertir un cambio de canon = `git revert`/`git checkout canon-vX.Y.Z` +
  re-ejecutar `ensure.py`; las sombras de proyecto quedan registradas en su propio git.

## 19. Enrutado de dominios y propiedad de seguridad (v2.5.0)

Para que las skills se invoquen en el momento adecuado y sin solapamientos, cada tipo de
trabajo tiene UN único dueño. Las demás skills pueden consultar al dueño (referencia),
pero no replican su lógica ni auditan su dominio.

| Dominio | Dueño | Nota |
|---|---|---|
| Investigación, fuentes, citas, CVEs/incidentes del stack | buscatron-research | alimenta la Fase 0 de auditorías |
| Diseño/refino de prompts y guardrails de prompts | mipa | su «seguridad constructiva» = guardrails de prompts, NO auditoría de apps |
| Diseño visual/UI y auditoría QA-VISUAL | ui-ux-pro-max | hallazgos visuales → registro qa (zona `qa`) |
| Higiene/calidad continua de un proyecto (puertas locales: pytest, ruff, i18n…) | el proyecto (AGENTS.md + scripts/) | las puertas viven en el repo del proyecto; la skill QA canónica transversal es software-qa-guard |
| Plan de mejoras, QA funcional, estructura, lotes de docs | software-qa-guard | registra findings (FQ-####) de cualquier skill |
| **Seguridad de aplicaciones y despliegues (código + config)** | **security-audit** | **dueño único**: auditoría, triage, threat models, validación de parches |

Reglas de enrutado:
- **Trigger de seguridad**: consultas o artefactos que mencionen vulnerabilidades, CVEs,
  secretos/credenciales, dependencias, inyección, auth/sesiones, hardening, pentest,
  «listo para producción» o revisión pre-release → invocar `security-audit` (el modo
  según alcance: guidance / diff review / unit review / 6 fases). Ninguna otra skill
  hace ese trabajo.
- **Handoff de findings**: `security-audit` emite sus findings confirmados al registro de
  mejoras del proyecto (evento §3 con `to: qa` y severidad calibrada) y los parches
  Propuestos→Plan vía `software-qa-guard` si el proyecto lo usa.
- **Seguridad operativa del agente** (no destructivos, puertas locales, i18n) NO es
  dominio de security-audit: vive en el AGENTS.md del proyecto (reglas de repo y puertas
  locales que declare).
- **Anti-duplicación**: si una skill detecta un problema de seguridad fuera de su
  dominio, lo registra como finding y lo enruta; no lo audita ni lo corrige ella misma.

## 20. Ciclo de vida de skills temporales (v2.6.0)

Durante la planificación o implementación de un plan (p. ej. el planificador de
software-qa-guard), una skill puede considerar útil crear una skill efímera para
encapsular pasos repetitivos de esa tarea concreta. Una skill temporal es **broza por
diseño**: existe solo mientras dura la especificación que la creó y se elimina al cerrar.

- **Declaración (doble gate):** nombre con prefijo reservado `tmp-<slug>` y frontmatter
  con `temporary: true` y `tmp-expires: AAAA-MM-DD` (fecha límite; no más de 30 días
  desde su creación). Opcional: `tmp-owner: <id-del-plan>`.
- **Ubicación y alcance:** solo donde nace (skills/ del canon o skills/ del proyecto).
  El kit NO las despliega ni las versiona: `hooks.py` y `skill_pointers.py` ignoran
  `tmp-*` (no son portables ni sync-ables).
- **Cierre obligatorio:** al completar la especificación/plan, quien la creó la
  ELIMINA (o la mueve a archive/ del proyecto). La eliminación automática está
  autorizada SOLO con el doble gate `tmp-` + `temporary: true`; eliminar cualquier otra
  skill requiere aprobación explícita del usuario.
- **Detección de broza:** `skill_audit.py` marca (área `tmp`): `tmp-*` sin marcador,
  `temporary: true` sin prefijo, temporal sin `tmp-expires`, temporal **expirada**
  (sev 2: la especificación terminó y la broza sigue) y skill estable que referencia
  una `tmp-*` (rompería al eliminarla).
- **Acoplamiento prohibido:** ninguna SKILL.md estable, ninguna sección del CONTRACT y
  ningún fichero de proyecto pueden referenciar una `tmp-*`.

## 21. Gobernanza de ficheros directores y presupuesto de lectura (v2.7.0)

**Ficheros directores** (lista canónica): `README.md`, `AGENTS.md`, `STATUS_REPORT.md`,
`PROJECT_MAP.md`/`.json`, `CONTEXT_INDEX.md`, `PROJECT_STRUCTURE.md`, `ARCHITECTURE.md`,
`DEPENDENCIES.md`, `CONTRIBUTING.md`, `ATTRIBUTION.md`, `CHANGELOG.md`, `STATUS_LOG.md`,
`PROJECT_CONTEXT_ANCHOR.md`/`.json`. Los `.bak`/`.sha256` del anchor son transitorios
derivados, no fuente canónica.

**Regla de cambio (propuesta → aprobación → aplicación)**: toda modificación de un director
requiere, ANTES, una propuesta que nombre: (a) el problema con evidencia (tamaño,
duplicación, coste observado), (b) el fix, y (c) alternativas A/B/C con trade-offs y
**coste en tokens**. El usuario Aprueba; el agente aplica solo la versión aprobada.
`AGENTS.md` es el caso especializado con herramienta (`interop/agentsmd.py` con
propuesta→`--approve`→apply); el resto del listado sigue el mismo protocolo. Extiende
§11.4 a todos los directores.

**Presupuesto de lectura**: la lectura obligatoria se declara en `CONTEXT_INDEX.md` con
topes en bytes, espejados en `hygiene.read_budget_kb` (defaults del kit). `hygiene report`
avisa de los ficheros que superan su tope; los excesos se resuelven con **rotación**, no
borrando contenido.

**Una vista por dato**: cada dato (estructura, grafo de dependencias, estado…) vive en una
fuente canónica; el resto son vistas generadas o punteros. Duplicar el mismo dato en varios
ficheros es un hallazgo: deriva entre vistas + gasto de tokens en lecturas repetidas.

**Rotación obligatoria**: un director que supere su tope se rota a `archive/` con manifiesto
(`interop/archive.py`), conservando en su sitio la porción reciente. Ningún truncado sin
rotación previa.

**Mínimos de directorio (principio del usuario, 2026-12-18)**: no crear un fichero
director nuevo cuando uno existente ya cubre el dato; preferir rotación y extensión
antes que ficheros nuevos; cada director lleva solo lo necesario — sin vistas
duplicadas, sin histórico (va a `archive/`) y sin contenido generado consultable
con herramientas. **Detección proactiva**: si el agente observa hinchazón,
duplicación o broza en un director, la reporta con evidencia antes de que se
acumule. La alineación usuario↔agente sobre estos ficheros es continua: el coste
de lectura de los directores es coste del workflow, y se minimiza como se minimiza
el código.

**Convención de secciones STATUS_REPORT (v2.7.4)**: el contenido vivo de todo STATUS_REPORT se organiza en exactamente cuatro bloques H2 con rol único — **Estado** (foto actual: dónde está el proyecto y su kit), **Pendiente** (Remaining Work y disparadores condicionales), **Política** (decisiones vigentes e ideas diferidas/out-of-scope) y **Historia** (rotaciones y punteros a `archive/`). Los títulos pueden llevar alias entre paréntesis para grep (p. ej. `## Remaining Work (Pendiente)`), pero el rol es único: la curación (`curate.py`), los gates de seed y la lectura reactiva clasifican por rol, no por texto libre. Duplicar un rol en dos bloques, o dejar un bloque sin rol asignado, es un hallazgo de higiene (§21), no un error de formato.

## 22. Puerta de publicación segura en GitHub (v2.8.0)

**Norma crítica e inviolable (usuario, 2026-12-24):** ningún contenido se publica en
GitHub —ni en ningún remote público— desde el harness del usuario sin pasar antes una
auditoría interna de seguridad que garantice la no filtración de información del usuario.
Aplica a TODO proyecto del usuario (repo de skills incluido), sin excepción.

**Prohibido publicar** (bloqueo duro — ERROR en `publish_audit.py`):
- Datos personales del usuario (nombres reales, emails, cuentas).
- Rutas internas del ordenador no saneadas (`C:\Users\<username>\…`, `/home/…`,
  identificadores de sandbox del harness).
- Credenciales, tokens, claves API o claves privadas.
- Capturas de pantalla del usuario o su ordenador y cualquier medio binario
  (imagen/audio/vídeo) no destinado a publicación.
- Datos de apoyo / estado runtime: `skill_state/`, `events.jsonl`, `universal_state.json`,
  `intents.json`, briefs, logs, caches, `archive/`, `quarantine/`, `_legacy*/`.
- Documentos internos de trabajo: `STATUS_REPORT.md`, `UPSTREAM_ISSUE_*.md`, `PLAN_*.md`,
  configs de workspace (p. ej. `hygiene.json` de la raíz del canon).

**Permitido**: software en desarrollo con sus propios bugs o fallos de seguridad de
aplicación — la norma protege la información del usuario, no la calidad del software.

**Mecanismo** (antes de CADA publicación; re-auditar en cada actualización):
1. `python interop/publish_audit.py export --dest <dir>` — snapshot público desde el
   canon: excluye internos/runtime y sanea rutas/username (`~/.agents`, `%USERPROFILE%`).
2. `python interop/publish_audit.py audit <dir>` — gate: **0 ERRORs** (exit 0) para publicar.
3. Publicar desde el directorio export con **historia fresca**; el canon NO recibe
   remotes (decisión 2026-12-10 vigente) → sin fuga de historial.

**Duda → exclusión**: ante contenido ambiguo, excluir y documentar la decisión.

## 23. FAMILY — dominio de skills, roster y contrato estricto (v2.9.0)

**FAMILY** es el nombre de dominio local del repositorio canon de skills
(`~/.agents`: kit interop + skills). Cada skill es un **miembro** de
la familia con sus areas de competencia. El nombre de publicacion previsto es
`family-agents` (GitHub). Mencionar FAMILY segmenta tareas globales (workflow, nueva
skill, iteracion) frente a proyectos individuales (ROMformator, Buscatron, Muxeator),
que son consumidores del canon y replicaran estas mismas reglas en fase posterior.

**Roster (fuente unica de verdad)**: `family.json` en la raiz del canon
(`schema: family.v1`). Cada miembro declara `name`, `version`, `status` y
`competencies`. Las versiones se sincronizan con el frontmatter de cada
`SKILL.md` (§18); el roster NUNCA se edita a mano sin tocar la skill.

**Cláusulas estrictas NO violables (bloqueantes, auto-auditadas por
`tests/test_family_contract.py`)**:

- **B1 Roster 1:1:1** — `family.json` ↔ directorios `skills/` ↔ frontmatter
  `name`/`version` de `SKILL.md` deben coincidir exactamente (sin faltantes, sin
  sobrantes, sin drift).
- **B2 Cero PII** — ningún artefacto de FAMILY (roster, CONTRACT, skills) puede
  contener datos sensibles del usuario: rutas internas con nombre de usuario real,
  secretos, emails personales, ids de sandbox, pantallazos. Gate: 0 ERROR de
  `publish_audit.findings_for_text` / `publish_audit audit` (§22).
- **B3 Calidad por miembro** — toda skill miembro pasa `skill_audit` (0 hallazgos) y
  su suite pytest antes de tag o publicación.
- **B4 Versionado** — semver + tags `canon-vX.Y.Z` (§18) obligatorio en todo cambio
  de FAMILY; bumps de skill documentados en CHANGELOG del kit.
- **B5 Publicación saneada** — GitHub solo recibe snapshots vía `publish_audit.py
  export` (sanitiza rutas/usuarios, auto-audita el resultado). El historial git
  local NO se publica nunca en bruto; el snapshot remoto lleva historial propio.
- **B6 Sin fugas runtime** — `.muxeator`, scratch, `archive/`, `quarantine/`,
  `_legacy*/` y artefactos transitorios quedan excluidos de publicación (hygiene
  §21 + `test_no_runtime_leaks.py`).
- **B7 Advertencia obligatoria** — cualquier decisión que entre en conflicto con
  B2/B6 debe advertirse al usuario ANTES de ejecutarse (regla INVIOLABLE del
  usuario, 2026-12-24).

**Adaptabilidad**: los proyectos consumidores adoptan B1-B7 como plantilla
per-project (perfil §4); FAMILY es el template y el orquestador.

### 23.1 Sistema canónico de repositorios y versionado (workflow diario)

Flujo canónico para cualquier repo del usuario (FAMILY y consumidores ROMformator/
Buscatron/Muxeator y futuros). Reglas B1-B7 (§23) se adoptan per-project vía perfil §4;
FAMILY es la plantilla.

1. **Repo local primero**: cada proyecto es un git local (ramas, commits frecuentes,
   `CHANGELOG` + semver; en skills del canon, tags `canon-vX.Y.Z` — §18). Sin remote
   hasta aprobación explícita del usuario.
2. **Gates antes de publicar**: pytest verde + `skill_audit` 0 hallazgos (skills) +
   `hygiene` limpio + `publish_audit audit` 0 ERRORs sobre el working tree.
3. **Publicación = snapshot saneado, jamás historial en bruto**:
   `python interop/publish_audit.py export --canon <dir> --dest <tmp>` →
   `python interop/publish_audit.py audit <tmp>` (0 ERRORs obligatorio) → en el dest,
   `git init` + commit único → add remote → push solo con aprobación del usuario y
   credenciales resueltas (GCM). El historial local no auditado NUNCA se pushea (B5/B6).
4. **Re-auditar el remoto antes de cada push incremental**: el snapshot destino se
   re-exporta y re-audita desde cero; si el gate falla, se corrige en local y no se
   publica (la puerta no se salta ni con `--strict` desactivado).
5. **Tags y releases**: cada publicación asociada a un estado canónico lleva tag
   (`canon-vX.Y.Z` en FAMILY); el remote recibe el snapshot etiquetado equivalente.
6. **Rollback**: `git revert`/`checkout` en local + re-export; el remote nunca se
   reescribe por la fuerza sin decisión explícita del usuario (B7: advertir siempre).

Adaptabilidad: los consumidores sustituyen `<dir>` por su raíz, sus gates propios por los
del paso 2 y sus tags por `proj-vX.Y.Z`; las reglas 3-6 y B1-B7 no se relajan.

### 23.2 Publicación en verde (default vigente desde 2026-12-24, aprobación del usuario)

Decisión del usuario (2026-12-24): **default para TODOS los proyectos** (FAMILY y
consumidores, presentes y futuros). Flujo automático al cerrar un ciclo de implementación:

1. Gates completos verdes: pytest + skill_audit 0 hallazgos + hygiene limpio.
2. Export saneado (`publish_audit.py export`) + `audit` **0 ERRORs obligatorio**.
3. Si 1-2 son verdes: push automático del snapshot al remote del proyecto (GitHub
   actúa como copia de seguridad PÚBLICA del estado local; sin historial, noreply,
   snapshot commit único). El usuario NO necesita dar GO por publicación: la
   aprobación es standing y revocable con un mensaje.
4. **Hardening binarios (v2.10.0, whitelist v2.11.0)**: `export` descarta
   ficheros binarios por extensión (`BINARY_EXTS`: imágenes, audio/vídeo,
   fuentes, empaquetados, binarios, pickles…). Habilitación explícita:
   `BINARY_ALLOW` (publish_audit) — lista blanca de rutas concretas; cada
   entrada exige registro en CHANGELOG (habilitación NO silenciosa, con
   revisión del usuario como origen).
5. B7 sigue activo: toda decisión que entre en conflicto con B2/B6 o la regla
   INVIOLABLE (cero filtración de datos personales) se advierte ANTES de ejecutarse.
6. Edición online no existe: el remote es espejo publicado del canon local, nunca
   la fuente de edición; retirar contenido del remote exige decisión explícita.
7. **Orquestador `interop/publish.py` (v2.11.0)** — la cadena anterior en un solo
   comando, idempotente, con corte automático ante gate rojo (rc 2, no publica):
   - `publish` : gates (tree-clean/pytest/skill_audit/hygiene) → export → audit
     0E → clone remoto + espejo de ficheros → commit snapshot noreply → tag
     (`--tag` o bump patch automático del último `canon-v*`) → push → verificación
     `ls-remote` (main y tag == HEAD).
   - `status`  : mide el desfase fichero a fichero entre el export local y la
     punta remota. Sin publicar; responde "¿estamos al día?" en un comando.
   - `restore` : recuperación ante desastre — clona el remoto → audit 0E duro →
     despliega el snapshot saneado al destino con `--apply` (por defecto dry-run;
     P3: apply solo con aprobación explícita). El remoto nunca es fuente de
     edición; restaurar no es editar.
   Invariantes intactos: nunca se pushea historial local (B5/B6), nunca el árbol
   local en bruto (solo export saneado), audit 0E, noreply, sin force-push (B7).

## 24. Changelog

- **v2.11.0 (2026-12-24)**: §23.2.7 orquestador `interop/publish.py`
  (publicación en verde en un comando: publish/status/restore; gate rojo ⇒ abort).
  `BINARY_ALLOW`: lista blanca explícita de binarios publicables (§23.2.4, cada
  entrada con registro CHANGELOG); el audit respeta la whitelist en las reglas
  media/binary. Tests `test_publish_orchestrator.py` (4).
- **v2.10.0 (2026-12-24)**: §23.2 publicación en verde = default para todos los
  proyectos (standing approval del usuario) + hardening binarios en `export`
  (`BINARY_EXTS`, test `test_binary_export_blocked`).

- **v2.9.1 (2026-12-24)**: §23.1 sistema canónico de repos/versionado (workflow diario
  publicable-auditable, adoptable por consumidores).
- **v2.9.0 (2026-12-24)**: §23 FAMILY — dominio local del canon de skills, roster
  `family.json` (schema family.v1), clausulas estrictas B1-B7 auto-auditadas
  (`tests/test_family_contract.py`); repo de publicacion previsto `family-agents`.

| Versión | Fecha | Cambios |
|---|---|---|
| v2.8.0 | 2026-12-24 | **Puerta de publicación segura** (nueva §22, crítica, usuario 2026-12-24): gate anti-filtración de información sensible + herramienta `interop/publish_audit.py` (audit/export). Changelog renumerado §22→§23. Ritual §18: refs v2.8.0 + SHA nuevo + bumps de parche en 5 SKILL.md. |
| v2.7.4 | 2026-12-22 | **Convención de secciones STATUS_REPORT** (§21): cuatro bloques H2 con rol único (Estado/Pendiente/Política/Historia) con alias grepables; curación y lectura reactiva clasifican por rol. Sin cambios de protocolo. |
| v2.7.3 | 2026-12-19 | **Rename de skill**: `mipa-lean` → `mipa` (nombre original; corrección del usuario). Refs vivas actualizadas (línea de estado, frozen-legacy copies, §19 routing); directorio `skills/mipa/`. Histórico intacto. |
| v2.7.2 | 2026-12-18 | **Rename de director canónico**: `ESTRUCTURA_PROYECTO.md` → `PROJECT_STRUCTURE.md` (§21 cohesión idiomática: todos los directores en inglés). Lista canónica, hygiene (RAILS + read_budget_kb), rails + templates y sqg actualizados; refs de las 5 skills a v2.7.2 (pines SHA vía sync-sha). Sin alias: los proyectos se resincronizan con `ensure.py`. |
| v2.7.1 | 2026-12-18 | **Mínimos de directorio** (§21, principio del usuario): no crear directores redundantes; cada director solo con lo necesario (sin vistas duplicadas, sin histórico, sin contenido generado consultable con herramientas); detección proactiva de hinchazón/broza con evidencia. Kit: `archive.py` corrige la dirección del recorte de presupuesto (archiva las más viejas por fecha; el orden nuevo-primero no está garantizado en logs reales) + `tests/test_archive.py`; `rails.py verify` solo marca PROJECT_MAP.md stale si es vista AUTO-GENERATED (§21: los punteros ya no generan falsos positivos). Additivo, sin break. |
| v2.7.0 | 2026-12-18 | **Gobernanza de ficheros directores** (nueva §21): lista canónica de directores, protocolo propuesta→aprobación→aplicación (extiende §11.4 más allá de AGENTS.md), presupuesto de lectura (`hygiene.read_budget_kb`, avisado en `hygiene report`), una vista por dato, rotación obligatoria vía `archive.py`. Kit: `hygiene.py` v2 — `artifact_dirs` con edad propia, `purge` automático vía `auto` (lo invoca `ensure.py` en cada despliegue), `restore --list`, configs por unión `*_add`. Additivo, sin break. |
| v2.6.0 | 2026-12-18 | Ciclo de vida de **skills temporales** (nueva §20): prefijo reservado `tmp-`, doble gate `tmp-` + `temporary: true`, `tmp-expires` obligatorio, el kit no las despliega (hooks/pointers las ignoran), eliminación automática al cerrar la especificación solo con doble gate y detección de broza en `skill_audit.py` (área `tmp`). §19: el dueño de higiene/calidad continua pasa a ser el proyecto (AGENTS.md + scripts/) — se elimina `muxeator-qa-hygiene` del canon (su contenido vivo ya estaba en el AGENTS.md del proyecto Muxeator y en software-qa-guard). Changelog renumerado §20→§21. Additivo, sin break. |
| v2.5.0 | 2026-12-18 | Enrutado de dominios y propiedad de seguridad (§19): dueño único por dominio (seguridad = security-audit), triggers, handoffs de findings vía eventos §3 y anti-duplicación. §8: ritual de bump con sync de pins (`hooks.py sync-sha`, dos formatos). §5: nota de enrutado de seguridad. Additivo, sin break. |
| v2.4.1 | 2026-12-16 | Fix bug de presupuesto en `archive.py`: la condicion del loop de recorte medía `live - sum(keep)` (el preámbulo) en vez de los bytes conservados; el recote nunca activaba con logs sobre presupuesto. Corregido a bytes reales del `new_log`; verificado en Muxeator (222099 B -> 198983 B, 13 entradas archivadas sin pérdida). |
| v2.3.1 | 2026-12-10 | Rotación de log implementada: `archive.py` (retención ~90d + presupuesto -> `docs/history/archive/`). TRIAL/APPLY, idempotente, sin pérdida. Additivo, sin break. |
| v2.4.0 | 2026-12-10 | Versionado de skills (§18): semver en frontmatter, CHANGELOG del kit, tags git `canon-vX.Y.Z`. |
| v2.3.0 | 2026-12-10 | Workflow estandar de contexto (§14); merge canon-gana + flag-de-conflicto y punteros por skill (§15); presupuesto anti-engordamiento (§16); hook de arranque (§17). Additivo, sin break. |
| v2.2.0 (rev.1) | 2026-12-08 | Normalizacion EOL->LF en todo el kit interop: SHA256 binario == textual (estabilidad del puntero). | Zona `ui` añadida a universal-state/2.2 (U1). `contract.py` y `ensure.py` alineados; migración automática v2.1→v2.2. |
| v2.1.0 | 2026-12-08 | Zonas `project_profiles` e `interop`; campos `attempt`/`cache_hit`; política AGENTS.md (§11); despliegue automático `ensure.py` (§12). |
| v2.0.0 | — | universal-state base; eventos; SOC gates; profiles. |
