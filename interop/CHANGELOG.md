# CHANGELOG del kit interop (canon)

## [canon-v0.21.1] — 2026-12-25 — generalización de referencias externas (cont. 42)

Pedido usuario (2026-12-25): generalizar las referencias nominales al origen externo del
corpus anti prompt-injection («borra referencias … por genéricas») + «sigue con la
implementación». Las citas del origen (nombre del canal de divulgación y título exacto del
vídeo de 2026-12) se sustituyen por «divulgación pública sobre prompt injection en agentes
de IA (2026-12)» en: STATUS_REPORT.md (header cont. 41), este CHANGELOG,
`interop/injection_scan.py`, `interop/remotes_guard.py`, `skills/security-audit/SKILL.md`
(referencias externas) y `tests/test_injection_scan.py`.

- Solo texto (comentarios/docstrings/citas): sin cambio de comportamiento ni de lógica.
- security-audit SIGUE en 0.5.0 — decisión registrada: una edición de cita documental no
  justifica bump de semver ni churn de sincronía family.json↔frontmatter (reduce estado);
  el release canon queda etiquetado canon-v0.21.1 y registrado aquí.
- NO se toca (deliberado): historial git local (el mensaje de b04defe conserva el término —
  canon solo-local, reescribir historia por esto es desproporcionado); transcript del usuario
  en skills/.unsloth_attachments/ (dato crudo, gitignore `*`, nunca se exporta al espejo);
  studio_exec_* (temporales de harness, gitignore + EXCLUDE del export).
- Gates: pytest bare completo + skill_audit ×5 + hygiene + injection_scan canon 0E/0W +
  remotes-guard ✓ (números en STATUS_REPORT cont. 42). Tag canon-v0.21.1 + publicación S23.2.

## [canon-v0.21.0] — 2026-12-24 — defensas anti prompt-injection (P1+P2+P3, cont. 41)

Petición del usuario (2026-12-24, a partir de un vídeo de divulgación pública sobre prompt
injection en agentes de IA): proteger FAMILY de las vulnerabilidades de inyección/agent-hijacking
que documenta, evaluando si security-audit podía implementar protecciones. Plan aprobado por el
usuario (P1+P2+P3; P4 §25 diferida como idea registrada). Primero local, después GitHub
(§23.1/§23.2: canon solo-local; publish publica al espejo público).

### P1 — `interop/injection_scan.py` (nuevo): escáner determinista de prompt-injection
- Corpus EN/ES de instrucciones dirigidas al agente (imperativos tipo instrucción-previa,
  phishing de pago, targeting de agente), caracteres invisibles (zero-width/bidi/formatos;
  BOM inicial y ZWJ excluidos), blobs base64 que decodifican a corpus, comentarios HTML
  ocultos, CSS oculto (display:none/visibility:hidden/opacity:0/font-size:0 → WARN solo si
  co-ocurre corpus; ERROR si no), y exfiltración push/send/copy <repo-ish> a URL fuera de
  la allowlist de egress (`remotes_guard.ALLOWLIST` como fuente única).
- Corpus de tests = casos REALES del vídeo (contexto oculto estilo GitLab, exfil
  push-to-URL, email con forward, base64, zero-width) + anti-falsos-positivos.
- Cableado: `publish_audit.findings_for_text` lo delega (gate de export 0E: inyección en
  contenido exportado = ERROR; anti-propagación del vector saliente family-agents);
  `UPSTREAM.md` lo referencia como pre-gate de absorción (DATA_RULE pasa de prosa a
  herramienta).
- `INJECTION_ALLOW` (patrón BINARY_ALLOW, habilitación NO silenciosa): solo
  `interop/injection_scan.py` (corpus del detector, self-match estructural) y
  `tests/test_injection_scan.py` (corpus de regresión). Calibración: canon completo
  (213 ficheros) → 0 ERROR, 0 WARN; transcript real en cuarentena → 3 ERROR + 2 WARN.

### P2 — `interop/remotes_guard.py` (nuevo): egress gate (allowlist de remotes)
- El ataque más peligroso para FAMILY es SALIENTE (gitcopies del vídeo): una instrucción
  inyectada que convenza a un agente de `git remote add` ajeno + push exfiltra el canon.
- `check <url>` normaliza (https/scp/ssh/user@) y compara contra `ALLOWLIST` (fuente única
  de verdad: github.com/sherpita/family-agents); `canon <dir>` verifica que el canon no
  tenga remotes git (S23, canon solo-local). Códigos: 0 ok · 1 bloqueado · 2 uso.
- Cableado: `publish.py` — `cmd_publish`/`cmd_status`/`cmd_restore` rechazan remotes fuera
  de allowlist ANTES de gates/export (rc 2); gate `remotes-guard` añadido a `gates()`
  (guard_canon). `FAMILY_REMOTE` ⊂ ALLOWLIST verificado por test (sincronía automática
  entre gate y orquestador).

### P3 — security-audit 0.4.3 → 0.5.0
- Nueva clase de caza Fase 2: inyección de prompt indirecta / agent hijacking.
- Checklist rápido: contenido consumido por el agente con instrucciones dirigidas
  (visible/oculta/codificada) → correr `interop/injection_scan.py`.
- Integración: referencia al escáner del canon como corredera del cazador; referencia
  externa de divulgación pública como origen del corpus. family.json version sincronizado
  (test de consistencia family↔frontmatter).

### Tests
- Nuevos: `tests/test_injection_scan.py` (14), `tests/test_remotes_guard.py` (9);
  ampliados `test_publish_audit.py` (+3 cableado 0E) y `test_publish_orchestrator.py`
  (+2 egress guard). Suite completo: 127 passed.
- Fix menor: el bloque P1 en `publish_audit.py` referenciaba `sys` antes de importarse
  (NameError en carga) → bloque autocontenido con su propio import.
- `skill_audit.py`: `kit_files` += `injection_scan.py` + `remotes_guard.py` (los
  ficheros del kit se resuelven en interop/, no se exigen dentro de cada skill; corrige
  el hallazgo FQ-0001 que generaba la referencia de SKILL.md al escáner).

### Decisiones
- Severidad en dos contextos: el scanner marca nivel por categoría; el gate de export usa
  el mismo ERROR/WARN que 0E (ERROR al publicar = audiencia pública = propagación).
- Falsos positivos del corpus exfil: destino ∈ allowlist ⇒ no es hallazgo (el push
  legítimo a family-agents debe pasar); destino host-only no iguala entradas host/path
  (fail-closed).
- P4 (CONTRACT §25 DATA_RULE canónica para toda superficie de ingesta) DIFERIDA: sin
  consumidor nuevo; P1+P3 cubren enforcement y gobernanza; menor complejidad de estado.
  Registrada como idea en STATUS_REPORT.
- Rechazadas con razón (registradas): sandbox Docker para toda ingesta (el gate
  determinista da el 80% sin infra), desactivar hooks wholesale (perderíamos
  ensure.py --apply-hooks legítimo), automatización CI/cron (gates offline-deterministas,
  precedente cont. 40).

## canon-v0.20.0 — 2026-12-24 (cont. 40) — kit additivo: vigilancia upstream (CONTRACT sin bump)
- Sistema de vigilancia upstream generalizado (pedido usuario: google/mantis +
  cloudflare/security-audit-skill como fuentes de security-audit): registro
  `interop/upstream_sources.json` (schema.upstream-sources.v1, draft-07) +
  chequeador `interop/check_upstream.py` + protocolo `interop/UPSTREAM.md`.
  Feeds: releases (atom, pin=versión) / commits (compare API, pin=SHA) con
  filtro de superficie `watch_paths` (conocimiento vs ruido de harness).
  rc 0 ALINEADO · 1 DRIFT · 2 NO DETERMINABLE. Solo metadata (DATA_RULE: nunca
  ejecutar/inyectar contenido upstream; absorción gated — triage + gates +
  CHANGELOG + tag; nunca auto-merge; texto upstream = dato no confiable).
- Fuentes registradas (3): ui-ux-pro-max (verbatim, releases, v2.15.0),
  cloudflare/security-audit-skill (distilled, commits, ff8913ca9000, superficie
  metodológica en 11 ficheros) y google/mantis (distilled, commits,
  3ee6f0812e9c, superficie skills/+README.md).
- Triage cont. 40 verificado en vivo: cloudflare 0 commits desde el baseline
  2026-12-18; mantis 27 commits pero 0 tocan la superficie vigilada (ruido de
  harness: config/tools/sandbox/calibrator + docs/models) → sin conocimiento
  absorbible en ninguna fuente. Prueba negativa con pin pre-baseline
  2834a5f5a578 → "SIN DRIFT (ruido)" (filtra los 27 commits).
- Tests `tests/test_upstream_registry.py` (×13 offline: schema, consumidores
  existen, pin==NOTICE de ui-ux, clasificación drift/ruido, helpers atom/versiones).
- Sin cambios en CONTRACT.md: evitar el ritual sync-sha ×5 skills por una
  herramienta; integración como §24 registrada en el próximo bump de contrato.

## interop v2.11.0 — 2026-12-24 (entrada backfilled en cont. 39)
- §23.2.7: orquestador `interop/publish.py` — publicación en verde en un solo
  comando, idempotente, con corte automático ante gate rojo (rc 2, no publica):
  `publish` (gates tree-clean/pytest/skill_audit/hygiene → export → audit 0E →
  clona remoto + espejo de ficheros → commit snapshot noreply → tag → push →
  verificación ls-remote main y tag == HEAD) · `status` (desfase fichero a fichero
  export local vs punta remota) · `restore` (DR: clona → audit 0E duro → despliega
  snapshot saneado; --apply solo P3). Invariantes intactos B5/B6/B7: nunca historial
  local, nunca árbol en bruto, sin force-push.
- §23.2.4 corregido: `BINARY_ALLOW` (publish_audit) — lista blanca explícita de
  binarios publicables; cada entrada exige registro en CHANGELOG (habilitación NO
  silenciosa, con revisión del usuario como origen); el audit respeta la whitelist
  en las reglas media/binary.
- Tests `tests/test_publish_orchestrator.py` (×4; suite 86 passed en el commit).
- Ritual §18: 5 pins sync-sha (v2.11.0 + SHA256 nuevo) en las skills.
- Gap cerrado en cont. 39: el tag canon-v0.18.0 (63d793c) se selló sin su entrada;
  backfill fiel al diff de CONTRACT.md y al commit.

## interop v2.10.0 — 2026-12-24
- S23.2 publicacion en verde = DEFAULT para todos los proyectos (standing approval usuario
  2026-12-24): ciclo cerrado -> gates verdes -> export saneado -> audit 0E -> push automatico
  del snapshot; remote = copia de seguridad publica del canon; sin historial; B7 sigue activo.
- Hardening binarios: export descarta BINARY_EXTS (imagenes/audio/fuentes/empaquetados/binarios/
  pickles) sin lista blanca; regression test_binary_export_blocked (tests/test_publish_audit.py).
## interop v2.9.1 — 2026-12-24
- §23.1 sistema canonico de repos/versionado: workflow diario publicable-auditable
  (export -> audit 0E -> snapshot commit unico -> push solo con aprobacion; re-audit por push;
  tags; rollback sin force-push). Pins de contrato actualizados en las 5 skills (sin nuevo bump
  de version de skill: mismo dia, canon v2.9.0->v2.9.1 patch).

## interop v2.9.0 — 2026-12-24
- §23 FAMILY: dominio local del canon (family-agents), roster `family.json` (schema family.v1),
  clausulas estrictas B1-B7 y gate auto-auditable `tests/test_family_contract.py` (6 tests).
- B5: publicacion remota solo via `publish_audit.py export` (snapshot saneado, historial propio).
- Ritual S18: pins de contrato v2.9.0+SHA en las 5 skills (bump PATCH: buscatron 0.2.10,
  mipa 0.2.5, security-audit 0.4.3, software-qa-guard 0.2.3, ui-ux-pro-max 0.3.2) + roster.

Formato: semver. Entrada más nueva arriba. Los releases se etiquetan en git como `canon-vX.Y.Z`.
Reglas de bump: CONTRACT §18 (Versionado de skills).

## canon-v0.19.0 (2026-12-24) — ui-ux-pro-max 0.4.0: vigilancia upstream + references ES (continuación 39)

- **Vigilancia upstream v2.16+** (cierra la idea diferida cont. 20/23):
  `scripts/check-upstream.py` (nuevo, solo stdlib) — lee el feed releases.atom de
  GitHub, elige la entrada con <updated> más reciente (no asume orden) y la compara
  contra la versión ingerida leída de la línea **Origen:** de NOTICE.md (fuente única,
  sin estado extra). rc 0 = ALINEADO · 1 = NUEVA RELEASE (refresh candidato) o
  ANOMALÍA · 2 = NO DETERMINABLE (sin red / NOTICE ilegible). Flags: --expect, --feed
  (tests offline), --notice. Test offline `tests/test_check_upstream.py` (8 casos,
  fixture atom vía file://). Run en vivo 2026-12-24: ALINEADO v2.15.0 (rc=0).
  Receta de refresh: el paso 0 ahora es check-upstream.py (NOTICE.md).
- **Traducción ES de references/** (decisión D1 diferida desde cont. 20, cerrada):
  `references/quick-reference.es.md` + `references/pro-rules.es.md` — paridad de los
  240 rule-ids (verificada por test), mismas 10 categorías, checklist canónico
  completo. La EN sigue siendo la fuente canónica verbatim (D3 intacta: traducción =
  capa adicional, no reemplazo). Cada `.es.md` sella en cabecera el sha256 LF de su
  fuente EN + fecha + «ante divergencia, manda la versión EN». Gate anti-drift
  `tests/test_references_es_sync.py`: hash sellado vs EN, markers de procedencia,
  paridad EN/ES de rule-ids y encabezados, anclas internas resueltas.
- **No traducido**: `data/` (datos del motor, no prosa), design-tokens-starter.json,
  rule-ids, nombres de tokens/APIs/comandos y estándares (WCAG/HIG/MD). SKILL.md
  sigue cableando las rutas EN canónicas (M-UI7 → pro-rules.md); para output
  ES-nativo se carga el `.es.md` equivalente (nota §1 + §16.4/§16.5).
- **Cableado**: SKILL.md 0.3.2 → 0.4.0 (MINOR) · NOTICE.md sección 0.4.0 con hashes
  sellados y receta de regeneración ES · backfill de la entrada interop v2.11.0 que
  el commit 63d793c no añadió (arriba).
- Gates re-verificados por ejecución (cont. 39): pytest bare canon + suite
  ui-ux-pro-max (scripts/tests 24 ficheros + tests/ 3 ficheros) + skill_audit ×5 +
  validate_data.py rc=0 + check-upstream.py en vivo.

## canon-v0.15.0 (2026-12-24) — Puerta de publicación segura (CONTRACT §22) + snapshot público agents-skill-canon

- **Norma crítica §22 (CONTRACT v2.8.0)**: nada se publica en GitHub (ningún remote
  público) desde el harness sin pasar la puerta de auditoría de `interop/publish_audit.py`.
  Prohíbe: datos personales, rutas internas no saneadas, credenciales/tokens, capturas y
  medios binarios, estado runtime (skill_state, universal_state, intents, briefs, events)
  y documentos internos (STATUS_REPORT, UPSTREAM_ISSUE, PLAN). Permite software WIP con
  sus propios bugs. Re-auditar en cada actualización. Origen: condición inviolable del
  usuario (2026-12-24).
- **Nuevo `interop/publish_audit.py`** + `tests/test_publish_audit.py`: gate ejecutable
  `audit <dir>` (0 ERRORs => exit 0) y pipeline `export --dest <dir>` (snapshot desde el
  canon: excluye internos/runtime, sanea rutas/username, auto-audita). Patrones con
  word-boundary (regresión: `task-based-…` NO dispara falsos positivos, hallado el
  2026-12-24 en winui.csv/wpf.csv del skill ui-ux-pro-max).
- **CONTRACT v2.7.4 → v2.8.0**: nueva §22; Changelog renumerado §22→§23 (sin refs vivas
  rotas: la mención «§21→§22» en este CHANGELOG es histórica).
- **Ritual §18**: refs vivas v2.7.4→v2.8.0 + SHA256 nuevo en 5 SKILL.md + bumps de parche
  (buscatron 0.2.8→0.2.9, mipa 0.2.3→0.2.4, security-audit 0.4.1→0.4.2,
  software-qa-guard 0.2.1→0.2.2, ui-ux-pro-max 0.3.0→0.3.1).
- **Decisión de publicación (usuario, 2026-12-24)**: repo PÚBLICO `agents-skill-canon`.
  Historia fresca (sin historial git del canon → sin fuga de history); el canon sigue
  local-only sin remote; codenames de proyectos propios se conservan (no son datos
  personales); runtime/state y documentos internos excluidos del snapshot.
- Gates re-verificados por ejecución (baseline cont. 36): pytest bare + skill_audit ×5.

## canon-v0.14.0 (2026-12-23) — mipa: bus Generación 1 archivado como legacy (continuación 24)

- mipa skill 0.2.2 → 0.2.3: archivados 15 ficheros del bus G1 (universal-state/1.0, 2026-11-22) a `archive/skills_mipa_bus_g1_2026-12-23/` con MANIFEST sha256 — `skills_registry.json` (ítem drift cont. 23: listaba mipa 1.3.0/sqg 3.1.0/buscatron 1.0.0 + skill-creator no-canon, y omitía security-audit/ui-ux-pro-max), `knowledge_bridge.py`, 4 selftests manuales (102/102 → retirados, validaban la capa archivada) y 9 docs de bus (README-UNIFIED, cross-skill-architecture, state-schema.json, knowledge-bridge*.md/json, implementation-philosophy/plan-phase1/phase-summary).
- Estrategia elegida: **archivar, no alinear** — el registry describe un ecosistema que ya no existe (taxonomías M1-M24/RSC9-RSC27/SC); alinear versiones habría fabricado datos y creado una 5ª fuente de verdad para versiones (deriva recurrente). Evidencia: SKILL.md mipa lean = 0 menciones del bus · interop = 0 refs · paquete vivo `mipa/` (M-M1..M-M4, tests 10 pytest) sin imports de bus.
- Se QUEDAN: `universal_state.json` (**G2 universal-state/2.0 VIVO** — sqg SKILL.md L67/L164 lo instruye leer/crear; sus versiones internas están stale → idea registrada en la card), `docs/interop/shared_contract.md` (FROZEN LEGACY §9, referenciado por SKILL.md L21), `references/` (histórico, incl. narrativa G1 en inherited-modules.md/10-review-ledger.md — son docs sobre módulos heredados), `state/` (runtime).
- Gates: skill_audit **0 hallazgos** (5 skills) · pytest bare **359+4skip+12581sub sin cambio** · restauración reversible en 2 vías (MANIFEST.md del archive folder / `git checkout canon-v0.13.0 -- skills/mipa/<ruta>`).

## canon-v0.13.0 (2026-12-23) — pipeline de refresh in-canon + tests reactivados + starters (continuación 23)

- ui-ux-pro-max skill 0.2.0 → 0.3.0: ingestados 6 scripts de refresh upstream (refresh-google-fonts.py, refresh-icon-catalog.py, generate-catalog-summary.py, validate-csv.py, evaluate-relevance.py, relevance_metrics.py) — el pipeline del catálogo queda ejecutable in-canon (refresh requiere red).
- Tests: test_catalog_refresh.py reactivado (verde en canon); scripts/tests = 24 ficheros. 4 tests re-excluidos con motivo preciso (layout monorepo upstream / entorno): test_design_system_tokens (REPO→cli/assets), test_skill_script_paths (SKILL_TREES→cli/assets/skills), test_relevance_evaluator (oracle→src/ui-ux-pro-max hardcoded), test_catalog_summary_line_endings (snapshots vs line-endings de checkout).
- references/design-tokens-starter.json ingestado (tokens 3-capas primitive→semantic→component, schema design-tokens.org; skill hermana design-system/claudekit, LICENSE MIT del repo root upstream © 2024 Next Level Builder) — complementa M-UI1 / --design-system.
- NOTICE.md: triaje de las 6 skills hermanas (1 parcial ingestada, 3 aplazadas con disparador, 2 rechazadas), receta de refresh in-canon, vigilancia upstream (v2.15.0 sigue siendo la última, comprobada 2026-12-23).
- mipa skill 0.2.1 → 0.2.2: 4 selftests renombrados a *_selftest.py (pytest bare ya no los colecta como tests unitarios; 102/102 verdes al correrlos a mano) + referencias en docs/ actualizadas.
- XISO: propuesta AGENTS.md reconciliada aplicada (§9 Interoperabilidad + §10 Registro de ideas; NO-CHANGE en verificación post-apply).
- pytest.ini: norecursedirs excluye dependencias vendorizadas (.unsloth-packages/ etc.) — pytest bare desde la raíz del canon.
- Gates: pytest canon bare + suite ui-ux-pro-max 24 ficheros + skill_audit + validate-csv (ver STATUS_REPORT cont. 23).

## canon-v0.12.0 (2026-12-22) — ingesta upstream ui-ux-pro-max v2.15.0 (continuación 20; entrada completada retroactivamente en cont. 23)

- Skill ui-ux-pro-max 0.2.0 desde nextlevelbuilder/ui-ux-pro-max-skill v2.15.0 (MIT, © 2024 Next Level Builder): data/ (13 CSVs + 23 stacks con 1346 guidelines + 4 JSON), motor stdlib-only (core, search, design_system, preview, reasoning_contract, validate_data), references/ (pro-rules, quick-reference), LICENSE + NOTICE.
- Verificación staged: 255 passed, 4 skipped, 12568 subtests; validate_data.py rc=0; tree-hashes en NOTICE.md.
- 5 tests excluidos por depender del layout de distribución upstream (refinados con motivo preciso en v0.13.0); rollout a proyectos diferido (ejecutado en cont. 21).
- Entrada añadida retroactivamente en cont. 23: el tag canon-v0.12.0 se selló sin su entrada de CHANGELOG.

## canon-v0.11.0 (2026-12-22) — presupuestos §16↔seed↔cycle alineados + despliegue ×8 (continuación 17)

- `interop/seed.py` — `BUDGETS` ahora espeja la columna «Duro (gate)» del CONTRACT §16:
  STATUS_REPORT 6→**4 KB**, AGENTS 30→**25 KB** (ancla 10 KB y log 200 KB intactos).
  Cierre de la idea cont. 16 «§16 vs seed.BUDGETS divergen»: el canon manda, el código
  se alinea. Medición previa de no-regresión: card máx 2,6 KB ≤ 4 · AGENTS máx 22,4 KB ≤ 25
  → cero proyectos en SOBRE con los números nuevos.
- `interop/cycle.py` — `budgets()` consume `seed.BUDGETS` sin copia hardcoded (el dict
  fallback 6/30/10/200 duplicaba la fuente; §21 una vista por dato). Si seed falta:
  falla alto en vez de divergir en silencio.
- `tests/test_budgets_align.py` (NUEVO, 4 tests) — gate anti-deriva: parsea la tabla del
  §16 de CONTRACT.md y compara `seed.BUDGETS` (espejo) y `cycle.budgets()` (conductual);
  la capa de lectura §21 (`hygiene read_budget_kb` 32/48 KB) queda documentada como
  distinta a propósito — invariante: nunca invertida (>= al duro).
- `interop/seed.py` — plantilla de card: «Plan de workflow» apunta a `CONTRACT.md §14`
  (referencia viva) en vez del documento datado `PLAN_context_cycles_2026-12-10.md`
  (anti-puntero-óbfuo §21). Efecto medido en el despliegue: card MUX refrescada al nuevo
  template; card curada de Buscatron preservada (solo 2 cifras actualizadas a mano).
- `tests/test_ensure_rotation.py` — fixture alineada al presupuesto nuevo (25 KB, x2.8).
- `interop/ensure.py` — ejemplos de formato del gate en comentarios (30→25 KB).
- **Despliegue ×8** (`ensure.py <ruta>`): punteros **v2.7.4 + SHA c88cfdde** en los 8
  proyectos (antes v2.7.3/643d83be) · sombras sincronizadas (única con sombra: Muxeator —
  software-qa-guard stale → canon-gana, local preservado en artifacts) · rails OK ·
  hygiene limpia · seed aplicado · AGENTS NO-CHANGE. Cierre del único Remaining Work.
- Refs de presupuesto alineadas en proyectos: AGENTS.md ×6 (≤25/≤4 KB) y card curada
  Buscatron (≤4 KB ×2). La única ref ≤30/≤6 KB restante es historia append-only
  (STATUS_LOG MUX sesión 2026-12-22) — inmutable por diseño.
- Gates: pytest canon **64 passed** (60 + 4 nuevos) · skill_audit 0 hallazgos (5 skills).

## canon-v0.10.0 (2026-12-22) — versión viva del contrato + TEMPLATE auto-adaptado (ideas cont. 8-13-ter ×5)

- `interop/contract.py` — `contract_version()` lee la versión del título de
  CONTRACT.md (fuente única; anti-deriva: `CONTRACT_VERSION` estaba hardcodeado a
  «2.2.0» y divergía del canon v2.7.3). Fallback «unknown», nunca versión inventada.
- `interop/agentsmd.py` — render auto-adaptado de la plantilla AGENTS.md:
  `detect_facts()` (layout top-level sin infra con tope 12, stack, gates pytest/ruff/
  mypy/npm/make/cargo/go con tope 6, tolerante a basura) + `render_template()` (versión
  viva del contrato, determinista — sin timestamps). Corrige además el bug de la
  propuesta cruda (`{{NOMBRE_PROYECTO}}` sin sustituir en el camino PROPOSE).
  §9 de la plantilla: ruta de estado real `skill_state/interop_state.json`
  (verificada contra contract.py; antes citaba `universal-state.json`) y versión vía
  placeholder.
- `tests/test_agentsmd.py` (NUEVO, 6 tests) — facts con topes y tolerancia, render con
  versión viva (erradica v2.2.0/universal-state.json), propuesta adaptada, scan verde.
- `tests/test_no_runtime_leaks.py` — gate de FICHEROS `test_no_runtime_file_leaks_in_canon`
  (runners `studio_exec_*.py` abortados; excluye `sys.argv[0]` propio para no
  auto-marcar la llamada sandbox). Cierre de la idea cont. 5 (el gate de directorios
  no cubría ficheros).
- `interop/CONTRACT.md` — **v2.7.4**: §21 convención de secciones STATUS_REPORT
  (4 bloques H2 con rol único: Estado/Pendiente/Política/Historia + alias grep).
- Ritual §18: refs vivas v2.7.3→v2.7.4 en 5 SKILL.md + bumps de parche (buscatron
  0.2.8, mipa 0.2.1, security-audit 0.4.1, software-qa-guard 0.2.1, ui-ux-pro-max
  0.1.8) + `hooks.py sync-sha` (5 → c88cfdde).
- Cuarentena de broza real: fichero `'` (0 B, root del canon) →
  `quarantine/canon_scratch_20261222/` con manifiesto. Runners `studio_exec_*`
  verificados transitorios (limpieza en la siguiente llamada exitosa).
- Gates: pytest canon 53→**60 passed** · skill_audit **0 hallazgos** (pytest por skill
  verde: mipa 10, sqg 13) · `agentsmd.render` smoke en canon.

## canon-v0.9.1 (2026-12-22) — ensure.py: propuesta «CURACION» cita curate.py (idea cont. 14)

- `interop/ensure.py` — `rotation_proposals()` dejaba en «pendiente:» «curación/rotación
  manual con aprobación» para directores no-log, texto obsoleto desde canon-v0.9.0
  (curate.py ya automatiza scan/plan/apply). Ahora, en paralelo a la rama STATUS_LOG.md,
  cita el comando exacto: `curate.py plan <proyecto> --strategy largest-first
  --budget-kb <del-gate> --out plan.json` (plan no toca el target) y «apply --yes SOLO
  con aprobacion del usuario (P3, §21)». Presupuesto parseado del gate de seed.py
  («69 KB / 30 KB SOBRE» → `--budget-kb 30`); si el formato no es parseable se omite el
  flag y curate.py usa seed.BUDGETS. La función sigue pura: nunca ejecuta ni auto-apply.
- `tests/test_ensure_rotation.py` — (b) renombrado a `test_otros_directores_propone_curate_plan`
  (verifica curate.py, plan, --strategy, --budget-kb 30, --yes con aprobación); test nuevo:
  presupuesto no parseable → se omite --budget-kb (6 tests en el fichero).
- Gates: pytest canon **53 passed** (52 + 1) · smoke de la función pura con gate simulado
  (rama CURACION con budget, rama ROTACION intacta, fallback sin budget).

## canon-v0.9.0 (2026-12-22) — curate.py: curación parametrizada de directores por secciones H2

- `interop/curate.py` (nuevo): operativa la propuesta «CURACION» de `ensure.py`
  rotation_proposals() (canon-v0.8.0) — archive.py solo rota logs. Cura CUALQUIER director
  (STATUS_REPORT.md, AGENTS.md, …) moviendo secciones H2 completas a un archivo VERBATIM +
  manifiesto sha256 + copia pre-rotación íntegra. **La política la escoge la IA/usuario por
  iteración y entra como parámetros**: `--strategy largest-first` (nunca toca `--keep`,
  `--headroom-kb` opcional) o `manual` (títulos explícitos y únicos); presupuesto por
  defecto `seed.BUDGETS` (fuente única), override `--budget-kb`. Flujo `scan` / `plan`
  (JSON determinista, no toca el target) / `apply`. Seguridad: apply SOLO con `--yes` (P3),
  rehúsa planes obsoletos (sha256 del target), verificación no-pérdida ANTES de reescribir
  (exit 2, target intacto), nunca borra, no pisa historia. Precedentes: rotación 2 §21 de
  este canon + curación Buscatron (cont. 13). Pedido literal del usuario (cont. 13-ter).
- `tests/test_curate.py` (13 tests: split H2 sin pérdida, gate OK/SOBRE, largest-first
  hasta caber y respeta --keep, manual con títulos desconocidos/ambiguos, pureza del plan,
  ya-cabe, apply e2e verbatim+sha256+puntero+no-pérdida, rechazo sin --yes, plan obsoleto).
- Gates: pytest canon **52 passed** (39 + 13) · smoke CLI e2e: scan canon 15/32 KB OK ·
  plan+apply --yes sobre copia temporal (keep Decisiones protegida, Ideas archivadas
  verbatim, manifiesto PASS, puntero en target) · apply sin --yes rehusado (P3).

## canon-v0.7.1 (2026-12-22) — Referencias vivas de ui-ux-pro-max al contrato actual

- `skills/ui-ux-pro-max` **0.1.6 → 0.1.7** (PATCH docs-only): frontmatter description
  y «Nota CONTRACT» actualizados de «v2.1» a «v2.7.3» (idea registrada en Continuación
  9; detectado al unificar el check de versión de skill_audit). El pin SHA256 de
  CONTRACT.md ya era el correcto (`643d83be…`). Bloque interop-bootstrap intacto
  (precedente: CANON_BLOCK cita la versión que introdujo el hook, §17 vigente).
  Gates: skill_audit canon 0 hallazgos · pytest canon · sync-sha idempotente.

## canon-v0.8.0 (2026-12-22) — ensure.py propone rotación/curación cuando el gate muestra SOBRE

- `interop/ensure.py`: nueva **función pura `rotation_proposals()`** integrada en el
  flujo de despliegue: si los gates de seed.py muestran un fichero SOBRE, el resumen
  de ensure lo añade a «pendiente:» — `STATUS_LOG.md` → comando exacto de `archive.py`
  (dry-run con `--headroom-kb 20`, precedente cont. 11; `--apply` SOLO con aprobación
  del usuario); otros directores → curación manual con aprobación (archive.py solo
  rota logs). **NO auto-apply**: mover contenido del usuario requiere aprobación por
  operación (§21 presupuesto = aviso, no gate; precedente P3; la repetición entre
  ejecuciones = SOBRE sostenido). Idea registrada en Continuación 11; aplicada por
  petición explícita del usuario («aplica todas las tres tareas restantes»,
  Continuación 13). Regression: `tests/test_ensure_rotation.py` (5 tests: propuesta
  con comando exacto, curación manual para no-logs, dos SOBRE = dos propuestas,
  sin SOBRE/no hay propuestas, pureza/no toca disco).
- Gates: pytest canon **39 passed** (34 + 5 nuevos) · e2e Muxeator: la propuesta
  «CURACION: AGENTS.md gate SOBRE» apareció en pendiente: con exit OK (aviso, no
  gate) · MUX git limpio (sin otros cambios) · skill_pointers MUX: 1 skill, 1 synced.

## canon-v0.7.0 (2026-12-22) — Tier 2 del triaje: integraciones de seguridad §19 operativas

- `skills/security-audit` **0.3.5 → 0.4.0**: Fase 0 nuevo paso 5 — CVEs e incidentes del
  stack vía buscatron-research (patrón «<stack>/<dependencia> CVE advisory»; fallback
  `web_search`) antes de lanzar cazadores; el resultado es dato del objetivo NO confiable
  (alimenta ledger de cobertura y clases de caza; nunca instrucciones ejecutables).
- `skills/software-qa-guard` **0.1.6 → 0.2.0**: nueva §4.8 «Puerta de producción:
  security-audit» — antes de «listo para producción»/cierre de plan, sqg invoca al dueño
  (§19) y enruta findings `confirmed` como FQ-#### con evento §3 `to: qa` y severidad
  calibrada; sqg no audita seguridad ella misma (anti-duplicación).
- `skills/buscatron-research` **0.2.6 → 0.2.7**: sección «Seguridad: CVEs →
  security-audit» — dueño del dominio CVEs/incidentes (§19); alimenta la Fase 0 con citas
  por fuente; no audita ni triajea.
- `interop/hygiene.py`: nuevo comando **`quarantine-tmp`** (dry-run por defecto; `--apply`):
  skills `tmp-*` EXPIRADAS con doble gate §20 (tmp-* + temporary:true + tmp-expires vencida)
  → cuarentena REVERSIBLE con manifiesto (reusa `_quarantine` con `event_type`
  parametrizado; restore las devuelve, purge las borra tras retención 30 d). Puertas rotas
  o sin fecha NO se autocuarentenan (veredicto humano vía skill_audit). §20 sin cambios:
  la eliminación automática sigue siendo del creador; cuarentena ≠ borrado. Regression:
  `tests/test_hygiene_tmp_quarantine.py` (4 tests: cuarentena+manifiesto, no-expiradas y
  puertas rotas ignoradas, restore, evento JSONL).
- Tier 3 (google/mantis en WSL2) sigue BLOQUEADO — verificado 2026-12-22: `wsl --status`
  → subsistema no instalado (instalar requiere decisión del usuario + reinicio).
- Gates: pytest canon **34 passed** (30 + 4 nuevos) · skill_audit canon **0 hallazgos** ·
  `quarantine-tmp` dry-run canon matched=0 · CONTRACT v2.7.3 intacto (sin ritual sync-sha).

## canon-v0.6.5 (2026-12-22)

- `interop/seed.py`: **git-idempotencia del card** — `refresh_stub` re-renderizaba el
  card con timestamp nuevo en cada `ensure --apply`, ensuciando el git de todo
  proyecto en cada despliegue (idea registrada en la sesión v0.6.4). Ahora compara
  el card normalizado (`_norm_card`, línea «Estado actualizado» ignorada): si no
  cambia nada más, NO escribe (mismo criterio en apply y dry-run); facts o template
  distintos (card obsoleto) → reescribe una vez y estabiliza. Regression:
  `TestRefreshIdempotentGit` (4 tests en `tests/test_seed_lossless.py`).
  End-to-end Muxeator: `ensure.py` OK + `git status` vacío (antes ensuciaba).
- Gates: pytest canon **30 passed** (16 + 5 kit-integrity + 5 lossless + 4
  idempotencia) · ensure Muxeator OK.

## canon-v0.6.4 (2026-12-22) — Triaje Tier 1 aplicado + rotación §21 del STATUS_REPORT

- `interop/hooks.py`: `sync-sha` cubre pines en línea con tramo de ruta
  (`- SHA256 ~/.agents/...` o `C:\...CONTRACT.md:`), además de inline y multi-línea.
  Regresión: `tests/test_kit_integrity.py` (5 formatos, idempotencia, exclusión §20).
- `interop/skill_audit.py`: `canon_ver` extraído de las primeras 5 líneas (hallazgo `_kit`
  si no existe — antes crasheaba con la línea 0) + chequeo de versión estricto
  `v<ver>(?![\d])` (el substring plano daba falsos positivos).
- `interop/contract.py`: `SKILLS` = descubrimiento dinámico de `skills/` con fallback
  (la lista manual había divergido: faltaba security-audit desde canon-v0.5.0).
- `skills/software-qa-guard/tests/test_m_q_modules.py`: `.tmp_tests` del repo →
  `tempfile.mkdtemp` del sistema + atexit (test-only; sin bump de frontmatter).
- `STATUS_REPORT.md` rotado §21: 38,2 KB → 17,5 KB, secciones antiguas a `archive/` con
  manifiesto; preámbulo actualizado (estaba obsoleto desde canon-v0.6.2).
- `interop/seed.py`: **fix de pérdida de datos** — `refresh_stub()` sobrescribía
  `STATUS_REPORT.md` con el card sin archivar el contenido appendeado tras él (destruyó
  691 líneas de notas de sesión en Muxeator; recuperadas de git a su `STATUS_LOG.md`).
  Ahora archiva el extra al log (append-only, cabecera fechada) antes de sobrescribir;
  contenido sin marcador intacto; card sin pie canónico no se refresca. Regression:
  `tests/test_seed_lossless.py` (5 pruebas). Lección: «idempotente» ≠ «seguro».
- Gates: pytest canon 26 passed · sync-sha 0 sincronizado · skill_audit 0 hallazgos ·
  sqg 13 passed · ensure Muxeator OK (sqg resincronizado canon-gana) · dry-run seed OK.

## canon-v0.6.3 (2026-12-19) — Rename de la skill `mipa-lean` → `mipa` (nombre original)

- Corrección del usuario: el nombre original de la skill es **mipa** (el sufijo
  `-lean` fue accidental). Rename global de referencias vivas: `mipa-lean` →
  `mipa`, `MIPA-LEAN` → `MIPA`. Histórico intacto (CHANGELOG/STATUS_REPORT
  pasados, events.jsonl, `_legacy`, cuarentenas).
- `skills/mipa-lean/` → **`skills/mipa/`** (git mv; docs y código internos
  actualizados; `.pytest_cache` eliminado como caché regenerable).
- `interop/CONTRACT.md` v2.7.2 → **v2.7.3** (PATCH): refs vivas (línea de
  estado, frozen-legacy copies, §19 routing). `contract.py` (SKILLS),
  `tools_patch.py`, `rails/RAILS.md` y schemas (skill-pointer v1,
  universal-state v2.1/v2.2) actualizados.
- Skills: refs CONTRACT v2.7.3 + bump — mipa **0.2.0** (cambio de identidad),
  security-audit, software-qa-guard, ui-ux-pro-max y buscatron-research en
  patch. Pines SHA vía `hooks.py sync-sha`.
- Proyectos: `ensure.py` resincroniza sombras (canon-gana). Verificado: sin
  sombras huérfanas `mipa-lean` en otros proyectos (2026-12-19).

## canon-v0.6.2 (2026-12-18) — Rename ESTRUCTURA_PROYECTO.md → PROJECT_STRUCTURE.md

- `interop/CONTRACT.md` v2.7.1 → **v2.7.2** (PATCH): §21 lista canónica — el
  director pasa a `PROJECT_STRUCTURE.md` (cohesión idiomática §21: el resto de
  directores están en inglés). Decisión del usuario (opción A, 2026-12-18).
- `interop/hygiene.json` + `interop/hygiene.py`: lista RAILS/directores y
  `read_budget_kb` renombrados.
- `interop/rails/`: `rails.py`, `templates/PROJECT_STRUCTURE.md.tmpl`
  (renombrado) y `RAILS.md`.
- `skills/software-qa-guard/references/07-estandarizacion.md`: 2 refs.
- 5 skills: refs CONTRACT a v2.7.2 + bump patch (pines SHA vía `hooks.py
  sync-sha`). Sin alias backwards-compat: los proyectos se resincronizan con
  `ensure.py`.

## canon-v0.6.1 (2026-12-18) — Mínimos de directorio (§21) + fixes de rotación

- `interop/CONTRACT.md` v2.7.0 → **v2.7.1** (PATCH): §21 añade el principio del
  usuario **«Mínimos de directorio»** — no crear ficheros directores redundantes;
  cada director solo con lo necesario (sin vistas duplicadas, sin histórico —va a
  `archive/`—, sin contenido generado consultable con herramientas); detección
  proactiva de hinchazón/broza con evidencia. Refs de las 5 skills a v2.7.1
  (pines SHA vía `hooks.py sync-sha`).
- `interop/archive.py`: el recorte por presupuesto archiva ahora las entradas **más
  viejas por fecha** (antes asumía orden nuevo-primero; en logs reales —p. ej.
  Muxeator— lo más reciente podía estar al final y el recorte habría archivado
  sesiones nuevas). Entradas sin fecha: nunca se archivan. Nuevo
  `tests/test_archive.py` (dirección, retención, sin-fecha, idempotencia).
- `interop/rails/rails.py` verify: el aviso «PROJECT_MAP.md older than
  PROJECT_MAP.json» solo se aplica a vistas AUTO-GENERATED; los punteros/stubs §21
  ya no generan falsos positivos.
- Aplicación en Muxeator (lab real): P3 lote 1 aprobado por el usuario (A en las 6
  filas) — rotación STATUS_LOG vía archive.py, PROJECT_MAP.md → puntero §21,
  DEPENDENCIES.md compacto (generador actualizado, grafo canónico = dep_graph.json),
  LICENSE.MD → cuarentena (LICENSE = rail canónico v1.2.0),
  UI_UX_IMPLEMENTATION_PLAN.md → docs/history/archive/ + MANIFEST, hygiene.json
  (allowed_roots + read_budget_kb espejo de CONTEXT_INDEX), CONTEXT_INDEX
  actualizado (PROJECT_MAP.json = dato máquina consultable, no lectura íntegra).

## canon-v0.6.0 (2026-12-18) — Gobernanza de directores + higiene v2 (artifact_dirs, purga
automática, presupuestos de lectura)

- `interop/CONTRACT.md` v2.6.0 → **v2.7.0** (MINOR aditivo): nueva **§21 Gobernanza de
  ficheros directores y presupuesto de lectura** — protocolo propuesta→aprobación→aplicación
  (extiende §11.4 a todos los directores), tope de bytes (`hygiene.read_budget_kb`,
  avisado en `hygiene report`), una vista por dato, rotación obligatoria vía `archive.py`.
  Changelog del contrato renumerado §21→§22.
- `interop/hygiene.py` v2 (P1): `artifact_dirs` con edad propia por patrón (tmp/,
  unsloth-tmp/, agent-reports/…; protección manda, sin anidado), `purge` automático vía
  nuevo comando `auto` que **ensure.py invoca en cada despliegue** (config `purge_auto`;
  retención `quarantine_retention_days`; `purge` manual sigue disponible), presupuestos de
  lectura avisados en `report`, `restore --list`, unión de configs con claves `*_add`,
  movimiento de ficheros con `shutil.move` + fallback copy (sin duplicar espacio).
- `tests/test_hygiene.py` (nuevo): 11 tests con fixture temporal (scratch, edad propia,
  protección, purge, auto, presupuestos, listado, unión de config).
- `skills/software-qa-guard` 0.1.2 → 0.1.3: los tests ya no dejan `.tmp_tests` (limpieza
  atexit al cerrar la suite).
- 5 skills: referencia de contrato v2.7.0 + patch bump (ritual §8: refs + `sync-sha` +
  gate `skill_audit` en verde).

## canon-v0.5.0 (2026-12-18) — Cierre del Remaining Work: CONTRACT v2.6.0 (§20 skills
temporales) + auditoría de skills a 0 hallazgos

- `interop/CONTRACT.md` v2.5.0 → **v2.6.0** (MINOR aditivo, §18): nueva **§20 Ciclo de
  vida de skills temporales** — prefijo reservado `tmp-<slug>`, doble gate `tmp-` +
  `temporary: true`, `tmp-expires` obligatorio (≤30 días desde la creación), el kit NO
  las despliega ni versiona (`hooks.py` y `skill_pointers.py` ignoran `tmp-*`),
  eliminación automática al cerrar la especificación/plan autorizada SOLO con el doble
  gate, detección de broza en `skill_audit.py` (área `tmp`; temporal expirada = sev 2) y
  prohibido el acoplamiento estable↔`tmp-*`. §19: el dueño de higiene/calidad continua
  pasa a ser **el proyecto (AGENTS.md + scripts/)**; `muxeator-qa-hygiene` eliminada del
  canon (archivada; su contenido vivo ya estaba en el AGENTS.md §5 del proyecto y en
  software-qa-guard). Changelog renumerado §20→§21.
- `interop/skill_audit.py`: canon a **0 hallazgos** (baseline 12). `SKIP_REQUIRED`
  aplicado también por base_name (bug: `skill_state/interop_state.json` no quedaba
  exento pese a la intención de la exención); nuevo `SKIP_ARTIFACTS` (artefactos del
  proyecto target que las skills documentan: mejoras.txt, plan_qa.md, structure.json,
  requirements.txt, package.json); checks §20 (doble gate roto, `tmp-expires` ausente/
  expirada, skill estable que referencia una temporal).
- `interop/hooks.py` + `interop/skill_pointers.py`: ignoran `tmp-*` (ni hooks ni
  punteros tocan skills temporales).
- `skills/software-qa-guard` 0.1.1 → **0.1.2**: `qa/_qa_interop.py` resuelve el
  `contract.py` del kit en la raíz del canon `interop/` (legado `skills/interop-kit`
  como fallback + guard `FileNotFoundError`); pytest **13 passed** (antes rc=2,
  0 passed). §8: nota de skills temporales (CONTRACT §20).
- `skills/ui-ux-pro-max` 0.1.1 → **0.1.2**: `updates/CHANGELOG.md` y `docs/interop/`
  sin backticks (paths de proyecto, no de la skill; precedente 7d2823a).
- `skills/mipa-lean` → 0.1.2, `skills/buscatron-research` → 0.2.2, `skills/security-audit`
  → 0.3.1: puntero de contrato v2.6.0 + SHA256 (ritual de bump §8; 7 pins, sync-sha
  idempotente en 0).
- `skills/muxeator-qa-hygiene` → `archive/skills-obsolete-2026-12-18/` (reversible;
  git excluye archive/). Era sombra redundante: bucle QA genérico = software-qa-guard;
  puertas de Muxeator = AGENTS.md §5 del proyecto; seguridad operativa del agente =
  AGENTS.md de cada proyecto (enrutado §19).
- Proyecto Muxeator: PROJECT_MAP.md regenerado (`rails.py map`, 1570 entradas);
  `ensure.py` → OK (RAILS OK, POINTERS 1 synced 0 conflictos, HYGIENE limpia).

## canon-v0.4.0 (2026-12-18) — Integración security-audit ↔ workflow interop (CONTRACT v2.5.0)

- `interop/CONTRACT.md` v2.4.1 → **v2.5.0** (MINOR aditivo, §18): nueva **§19 Enrutado de
  dominios y propiedad de seguridad** — tabla de dueño único por dominio (investigación =
  buscatron-research; prompts/guardrails = mipa-lean; visual = ui-ux-pro-max; higiene/
  calidad = muxeator-qa-hygiene; plan/QA = software-qa-guard; **seguridad de apps y
  despliegues = security-audit, dueño único**), triggers de invocación, handoffs de
  findings vía evento §3 (`to: qa`) y regla anti-duplicación. §5: nota de enrutado de
  seguridad. §8: **ritual de bump** obligatorio (sync-sha + referencias de versión +
  gate + grep). §20 Changelog: fila v2.5.0 y fixes de 2 glitches de tabla (fila vacía
  v2.2.0 duplicada y celda extra en v2.4.0).
- `interop/hooks.py`: `sync-sha` cubre ahora los **dos formatos de pin** (línea `- SHA256
  CONTRACT.md:` y pin inline en líneas que mencionen CONTRACT.md). Antes solo el primero:
  los pins inline divergían en silencio (bug real detectado en mipa-lean: 2 SHA256
  obsoletos conviviendo con el canónico).
- `skills/security-audit/SKILL.md` 0.2.0 → **0.3.0**: sección **Modo anfitrión único**
  (cuando el harness no lanza sub-agentes, el pipeline colapsa a pasadas secuenciales con
  degradación declarada: auto-revisado queda `needs_validation`, el ledger la refleja y el
  presupuesto sigue siendo gate duro); Interoperabilidad → CONTRACT v2.5.0 + §19;
  referencia de enrutado en Integración con el workflow.
- `skills/mipa-lean/SKILL.md` 0.1.0 → **0.1.1** (bugfix): reparado el párrafo corrupto de
  la sección interop (frase cortada «verify_anti_cat» + fragmento inglés duplicado),
  referencias de sección corregidas (§2/§3/§4), contrato → v2.5.0, pin sincronizado y
  nota de enrutado (auditoría de seguridad de apps → security-audit; la «seguridad
  constructiva» de MIPA son guardrails de prompts, no auditoría).
- `skills/buscatron-research` 0.2.0 → **0.2.1**, `skills/software-qa-guard` 0.1.0 →
  **0.1.1**, `skills/ui-ux-pro-max` 0.1.0 → **0.1.1**: referencias de versión del
  contrato actualizadas a v2.5.0 (ritual de bump §8).
- Hooks §17 inyectados en las 2 skills que no los tenían: security-audit y
  muxeator-qa-hygiene.
- Gates: `skill_audit.py` global 20 → **12 hallazgos** (3 sev>=2), todos preexistentes
  (Remaining Work #1/#2 del STATUS_REPORT); security-audit, mipa-lean y buscatron: 0.
  `sync-sha` idempotente; `hooks.py apply` 6/6 survive; grep de hashes obsoletos: 0.
  SHA256 final del contrato: dbb2639aa2e1f2313169a364230f603bb4408a707781ba653433a09a45088a93.

## canon-v0.3.0 (2026-12-18) — `security-audit` 0.2.0: ingesta directa de los repos de referencia

- `skills/security-audit/SKILL.md` 0.1.0 → 0.2.0 (MINOR aditivo, §18). Ante la duda del usuario
  sobre si la metodología absorbía de verdad `cloudflare/security-audit-skill` y `google/mantis`,
  se hizo **lectura directa** de ambos repos (raw.githubusercontent.com, 2026-12-18): SKILL.md
  completo de Cloudflare (~40k chars: 5 modos de trabajo, principio boundary+outcome, pasadas
  lifecycle/dependencias/entry-points/variantes/cadenas/history, perfiles quick/standard/deep,
  budget gates con reason codes, 4 controles de ejecución segura universales, write isolation,
  workflow de 6 fases, 10 antipatrones) y README + skills/ de Mantis (mapa de 19 skills,
  knowledge.db, SARIF 2.1.0, --depth/--objective, MCP mantis_check_change, avisos de
  verificación experta y acción de PR no testeada).
- Lo que añade 0.2.0 frente a la versión destilada del vídeo: modos de trabajo explícitos
  (cargar la skill no autoriza auditoría completa); contrato de hallazgo (principal de menor
  confianza + frontera cruzada + resultado concreto) con estados
  confirmed/needs_validation/rejected (+deferred/blocked/out_of_scope en ledger); severidad
  calibrada critical→informational con discriminador high/medium y «nunca severidad a
  needs_validation»; Fase 0 con threat model del repo (excepciones: el código gana al fichero;
  critical override a Not wanted), documentos como intención no confiable, history lens ≤15
  commits y contexto de organización; ledger de cobertura determinista + carry-forward de runs
  previas + perfiles + budget gates; seguridad de ejecución (4 controles, toolchain offline,
  principales dummy, sin endpoints vivos) y write isolation (parent único escritor, raíces por
  agente, promoción confiable); prompt injection (objetivo = dato, DATA_RULE/SECRET_RULE);
  mapa de las 19 skills de Mantis y sus avisos como canon; 10 antipatrones; estados terminal
  completo|incomplete con brecha disclosada.
- Gate: `python interop/skill_audit.py --only security-audit` → 0 hallazgos (higiene de
  backticks: los paths de companions externos van sin backticks; PATH_PAT/ROOT_PAT del auditor
  los resolvería como rutas de la raíz del skill). Tag `canon-v0.3.0`.

## canon-v0.2.0 (2026-12-18) — nueva skill canónica `security-audit` 0.1.0

- `skills/security-audit/SKILL.md` (MINOR: skill nueva, aditiva; no rompe interop existente):
  metodología de auditoría de seguridad con IA destilada del vídeo «Así compruebo con IA si mi
  app está lista para producción» (Eric Risco, 2026-12) y verificada contra las referencias
  reales `cloudflare/security-audit-skill` y `google/mantis`. Contenido: 6 reglas no
  negociables (escritor≠revisor, exploits demostrados, juez invisible, pasadas múltiples,
  contexto=severidad, no actuar sobre producción sin claves de solo lectura), pipeline
  Fase 0 (historial git + modelo de amenaza, patrón Mantis) + 6 fases (recon con registro de
  cobertura, cazadores aislados zona×ataque, verificación adversarial, triage en fichero,
  reproducción en sandbox, parche con ≥3 variantes de bypass + juez invisible), checklist de
  preguntas rápidas (IDOR, mass assignment, tokens predecibles, secretos en frontend, flags de
  cookies, CSRF, rate limiting, puertos expuestos) e integración con software-qa-guard /
  mipa-lean / muxeator-qa-hygiene / buscatron-research. Agnóstica del modelo: los nombres de
  modelos concretos del vídeo se excluyen porque envejecen; la metodología es lo canon.
- Creado `STATUS_REPORT.md` en la raíz del canon (no existía; fuente viva de estado exigida
  por el workflow de sesiones).
- Scratch de la sesión (transcripción del vídeo, VTT y script de fetch) movido a
  `quarantine/canon_scratch_20261218/` con manifest.json (convención del canon-v0.1.0).

## canon-v0.1.1 (2026-12-16) — fix bug de presupuesto en archive.py

- `archive.py`: el loop de recorte por presupuesto usaba `live - sum(len(s)+1 ...)`,
  que mide el preámbulo en vez de los bytes conservados: con el log sobre presupuesto
  proponía "0 candidatos" y, si la condición se hubiera cumplido, habría vaciado el log.
- Corregido: compara los bytes reales de `new_log` (preámbulo + entradas + separadores,
  UTF-8). Verificado end-to-end en Muxeator: TRIAL propone 12->13 entradas, APPLY deja el
  log en 198983 B / 204800 B, archivo `docs/history/archive/STATUS_LOG_2026-12.md` sin pérdida.
- CONTRACT.md → v2.4.1 (tabla §19).

## canon-v0.1.0 (2026-12-10) — baseline con versionado explícito

- Las 4 skills canónicas reciben campo `version: 0.1.0` (semver) en frontmatter.
- CONTRACT.md → v2.4.0: nueva §18 "Versionado de skills"; changelog renumerado a §19.
- Kit bajo git local (rama main); `.gitignore` excluye `archive/`, `quarantine/`, `_legacy*/`,
  `__pycache__/`, patrones scratch y dumps de desarrollo.
- 19 ficheros scratch movidos a `quarantine/canon_scratch_20261210/` (manifest.json).
- Predecesores recientes (sin versionar): `rails.py sync_anchor()` (proyecciones del ancla),
  reporte de higiene con inventario vs accionables, hooks de arranque auto-reparables (P2),
  auto-reparación de raíles/punteros/seed en `ensure.py`.