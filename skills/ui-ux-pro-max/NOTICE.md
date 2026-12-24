# NOTICE — ingesta upstream ui-ux-pro-max 0.2.0 (2026-12-22) + actualización 0.3.0 (2026-12-23) + 0.4.0 (2026-12-24)

**Origen:** https://github.com/nextlevelbuilder/ui-ux-pro-max-skill — versión 2.15.0 (skill.json), homepage https://uupm.cc.
**Licencia:** MIT, Copyright (c) 2024 Next Level Builder — copia literal en LICENSE. La atribución se conserva conforme a MIT.
**Descarga:** ZIP "ui-ux-pro-max-skill-main" en Downloads del usuario (2026-12, sin .git). **Ingesta al canon:** 2026-12-22 (continuación 20). **Actualización 0.3.0:** 2026-12-23 (continuación 23). **Actualización 0.4.0:** 2026-12-24 (continuación 39) — vigilancia upstream automatizada + traducciones ES de references/ (cierra D1).

## Qué se ingesta (upstream, verbatim)
- data/ — 13 CSVs de dominio + 23 stacks + 4 JSON (catalog-summary, data-provenance, google-font-licenses, phosphor-icons-upstream). Los 2 dumps regenerables SÍ se incluyen: los dependen test_data_contracts.py y validate_data.py.
- scripts/ — motor (core.py, search.py, design_system.py, preview.py, reasoning_contract.py, validate_data.py) + scripts/tests/ + fixtures/ (13 ficheros). **Desde 0.3.0 también:** pipeline de refresh (6 scripts, ver sección propia).
- references/ — pro-rules.md y quick-reference.md, texto upstream en inglés verbatim (decisión D3: evitar drift de traducción; la guía de uso en español está en SKILL.md §16). **Desde 0.3.0 también:** design-tokens-starter.json (ver triaje). **Desde 0.4.0 también:** traducciones ES de ambas guías (`*.es.md`) — la EN sigue canónica verbatim; sello sha256 de la fuente EN + gate anti-drift (ver sección 0.4.0).
- LICENSE — verbatim.

## Qué NO se ingesta
- 4 tests que dependen del layout del monorepo upstream o del entorno de checkout (motivos precisos verificados 2026-12-23): test_design_system_tokens.py (detecta REPO buscando cli/assets/skills/design-system/scripts/generate-tokens.cjs), test_skill_script_paths.py (recorre SKILL_TREES = árboles de distribución upstream), test_relevance_evaluator.py (el test oracle fija src/ui-ux-pro-max/scripts/tests/fixtures hardcoded), test_catalog_summary_line_endings.py (compara snapshots commiteados contra line-endings del checkout; canon normaliza al comitear). **Reactivado:** test_catalog_refresh.py (verde en canon). scripts/tests en canon: 24 ficheros.
- cli/ (wrapper npm/bun), projects/ (demos HTML), gallery/, screenshots/, docs/, stack/, README traducidos, .agents/plugins, .github: infraestructura de distribución upstream, fuera del alcance.
- Del skill hermana design-system: generación de slides y generate-tokens.cjs (fuera de alcance: canon text-only; tooling cjs).
- Skills hermanas (.claude/skills): triajadas 2026-12-23 (cont. 23) — veredictos en la sección propia.

## Triaje de skills hermanas (2026-12-23, continuación 23)
| Hermana | Versión | Veredicto | Motivo |
|---------|---------|-----------|--------|
| design-system | 1.0.0 | **Parcial INGESTADA** | references/design-tokens-starter.json (7426 B, tokens 3-capas primitive→semantic→component, schema design-tokens.org) complementa M-UI1/--design-system. Resto rechazado (slides, cjs). |
| banner-design | 1.0.0 (MIT propio) | Aplazada | Dominio marketing/banners/social — fuera del alcance UI de producto. Disparador: el usuario pida banners/ads. |
| brand | 1.0.0 | Aplazada | Brand voice/identidad — fuera del alcance. Disparador: el usuario pida trabajo de marca. |
| design | 2.1.0 (MIT propio) | Rechazada | Generación de logos depende de APIs de imagen externas (Gemini/Atlas Cloud/MuAPI/MartLLM) — choca con la restricción text-only de Unsloth; tokens/styling solapan con canon. |
| slides | 1.0.0 | Aplazada | Presentaciones HTML — solapa con capacidades generales. Disparador: el usuario pida generar decks. |
| ui-styling | 1.0.0 (LICENSE.txt propio) | Rechazada | Web-only (shadcn/ui + Tailwind), 5.6 MB — solapa con los stacks shadcn/html-tailwind y el motor de canon. |

Atribución del starter: skill design-system (claudekit), incluida en el repo upstream bajo su LICENSE root MIT (© 2024 Next Level Builder).

## Pipeline de refresh del catálogo (in-canon desde 0.3.0)
0. **Vigilancia primero** (cont. 39): `python scripts/check-upstream.py` — compara la última release de upstream (releases.atom) contra la versión leída de la línea **Origen:** de este NOTICE. rc 0 = ALINEADO → nada que hacer; rc 1 = NUEVA RELEASE → continuar con esta receta (o ANOMALÍA → verificar); rc 2 = sin red → reintentar después.
1. Re-descargar upstream (>= v2.15.0; última comprobada 2026-12-24 con check-upstream.py: v2.15.0, publicada 2026-08-13) a un directorio temporal.
2. Los scripts ya viven en canon (skills/ui-ux-pro-max/scripts/): refresh-google-fonts.py, refresh-icon-catalog.py, generate-catalog-summary.py (requieren red); validate-csv.py, evaluate-relevance.py, relevance_metrics.py (offline).
3. Ejecutar los refresh contra los registries/APIs upstream; regenerar catalog-summary.json; correr validate_data.py + validate-csv.py + la suite scripts/tests.
4. Versionar: actualizar este NOTICE + datos de verificación, commit canon, tag.

## Verificación de la ingesta 0.2.0 (2026-12-22)
- Suite upstream staged: 255 passed, 4 skipped, 12568 subtests passed (~29s).
- validate_data.py: rc=0 (~0.2s).
- Tree hashes upstream (data|scripts|references): 8478a033dfc32a483e2d49166f30a85681e1f8fcc495a2dd44ff263aa5ecec01|f6e252157ecc830b21fdad49606ad94a8dfab85972a828dea1b998ee49ca0ffb|cd85ab93845dfad2049972a645c44029e1c4feb42bb425c0a978c4cb1beae20b
- Sellado git: commit + tag canon-v0.12.0 (el contenido vive en el repo local, sin remote).

## Verificación de la actualización 0.3.0 (2026-12-23, continuación 23)
- 6 scripts de refresh ingestados; --help resuelve en los 6. Adaptaciones canon documentadas (las ÚNICAS diferencias no-verbatim de upstream, marcadas con comentario `# canon adaptation (cont. 23)` en cada fichero): validate-csv.py, generate-catalog-summary.py y evaluate-relevance.py soportan layout dual (upstream `src/ui-ux-pro-max/...` o canon `<skill>/...`). Los otros 3 (refresh-google-fonts.py, refresh-icon-catalog.py, relevance_metrics.py) quedan verbatim.
- test_catalog_refresh.py reactivado: verde en canon. 4 tests re-excluidos con motivo preciso (arriba). scripts/tests = 24 ficheros.
- Fixtures verificados 13/13 presentes (ingestados en cont. 20).
- references/design-tokens-starter.json ingestado (7426 B) con atribución (arriba).
- Vigilancia upstream: v2.15.0 sigue siendo la última release (GitHub releases + releasealert.dev, comprobado 2026-12-23); sin v2.16+.
- Batería offline (2026-12-23, tras adaptación): validate-csv.py rc=0 («36 runtime CSV files checked»); validate_data.py rc=0 («12 domain files, 23 stack files, ui-reasoning»); los 6 scripts resuelven --help.
- generate-catalog-summary.py --check: LIMITADO en canon — exige el README.md del repo upstream (infraestructura de distribución, no ingestada). En canon la integridad del catálogo la cubren validate-csv.py + validate_data.py + test_data_contracts.py (en la suite). El modo generación no se ejecutó (reescribe data/catalog-summary.json; correr solo en refresh real con revisión de diff).
- Scripts refresh contra red: no ejecutados (corren en el primer refresh real; receta arriba).
- Sellado git: commit + tag canon-v0.13.0.

## Actualización 0.4.0 (2026-12-24, continuación 39)

**Vigilancia upstream v2.16+ (cierra la idea diferida de cont. 20/23):**
- `scripts/check-upstream.py` (NUEVO, solo stdlib): lee el feed releases.atom de GitHub (sin auth), elige la entrada con <updated> más reciente (no asume orden del feed) y la compara contra la versión leída de la línea **Origen:** de este NOTICE — fuente única, sin estado extra. Flags: `--expect` (override puntual), `--feed` (tests offline), `--notice`.
- Exit codes: 0 = ALINEADO · 1 = NUEVA RELEASE (refresh candidato → continuar con la receta de arriba) o ANOMALÍA (upstream por debajo de lo ingerido) · 2 = NO DETERMINABLE (sin red / feed ilegible / sin línea Origen).
- Test offline: `tests/test_check_upstream.py` (8 casos; fixture atom vía file://, sin red). Ejecución en vivo 2026-12-24: ALINEADO v2.15.0 (rc=0).

**Traducción ES de references/ (decisión D1 diferida desde cont. 20, cerrada en cont. 39):**
- `references/quick-reference.es.md` + `references/pro-rules.es.md`: traducción fiel al español de las 2 guías EN — paridad de los 240 rule-ids (misma clave `slug`), mismas 10 categorías, checklist canónico completo. La versión EN sigue siendo la fuente canónica verbatim (D3 intacta: la traducción es una capa adicional, no un reemplazo).
- Política anti-drift: cada `.es.md` sella en cabecera el sha256 LF de su fuente EN + fecha + «ante divergencia, manda la versión EN». Hashes sellados 2026-12-24: pro-rules.md `a70245dd2ddd295d363cb162269aa692fae82ace82f435caf91ef79f5433565f` · quick-reference.md `96abf9945ed3f0b14a304d45a4d0a1453cce37f8130977caad0940415167eb3c`.
- Gate: `tests/test_references_es_sync.py` (hash sellado vs EN, markers de procedencia, paridad EN/ES de rule-ids y encabezados, anclas internas resueltas). Si un refresh actualiza la EN sin regenerar el ES, el gate falla.
- No traducido: `data/` (CSV/JSON — datos del motor, no prosa), `design-tokens-starter.json`, rule-ids, nombres de tokens/APIs/comandos y referencias a estándares (WCAG/HIG/MD). SKILL.md sigue cableando las rutas EN canónicas (M-UI7 → pro-rules.md); para output ES-nativo se carga el `.es.md` equivalente.
- Receta si la EN cambia (refresh futuro): traducir el delta en el `.es.md`, actualizar cabecera (sha256 + fecha), re-correr test_references_es_sync.py.

**Otros:** SKILL.md 0.3.2 → 0.4.0 (MINOR: script nuevo + recursos ES + cableado §1/§16.1/§16.4/§16.5). CHANGELOG del kit: entrada canon-v0.19.0 (+ backfill de la entrada interop v2.11.0 que el commit 63d793c no añadió — hueco detectado y cerrado en cont. 39).

## Auditoría de cierre residual (2026-12-23, continuación 29)

**Pregunta cerrada**: «¿queda algo absorvable en el ZIP de Downloads?» → **NO — verificado
con evidencia**. Diff completo de los 802 ficheros del ZIP (`ui-ux-pro-max-skill-main`,
sin .git) contra el canon (skills/ui-ux-pro-max + todo skills/ + interop/) por sha256:
**261 coincidencias byte-idénticas** (incluye las 3 adaptaciones canon 0.3.0 documentadas
arriba, que son las ÚNICAS diferencias de contenido esperadas); **541 sin coincidencia,
100% mapeados a exclusiones documentadas** (esta sección + tabla de triaje cont. 23).
Categorías NO explicitadas antes, cerradas ahora:

- **src/ui-ux-pro-max/templates/** (28 ficheros): plantillas mustache (base/skill-content.md,
  base/quick-reference.md + 26 platforms/*.json) con que upstream genera el SKILL.md de
  cada plataforma destino. Infraestructura de distribución — el doc upstream
  «las diferencias entre data/scripts/templates» confirma: src/ es la única fuente de
  verdad y .claude/ + cli/assets son espejos sincronizados. El SKILL.md del canon ya es
  la guía mantenida a mano (§16); las plantillas no aportan conocimiento de dominio.
- **scripts raíz upstream (5)**: smoke-domains.sh y smoke-stacks.sh (smokes CI de
  registries; equivalentes canon ya en la suite: validate-csv.py + validate_data.py +
  test_data_contracts.py), sync-release-version.mjs (release), validate-agent-guide.py
  y scripts/tests/test_community_docs.py (exigen layout monorepo upstream / READMEs —
  misma categoría que los 4 tests excluidos con motivo preciso arriba).
- **stack/ (24)**: NO es infraestructura de distribución sino un harness externo de
  terceros («Claude Website Design Stack»: ui-ux-pro-max + frontend-design de Anthropic +
  shadcn MCP + Playwright + subagent design-review, específico de Claude Code). Queda
  externo por la decisión «ingesta al canon en vez de instalar repos como skills
  externas»; su metodología (capas conocimiento/taste/feedback-visual + auto-revisión
  WCAG) ya está incorporada en las skills del canon (qa-guard QA-VISUAL, ui-ux-pro-max).
- Confirmaciones: .claude/skills = exactamente las 6 skills hermanas triadas en cont. 23
  (324 ficheros; veredictos en la tabla de triaje); cli/assets/skills = espejo npm de las
  mismas 6; gallery/, projects/, docs/, .github/, READMEs traducidos y raízes sueltas ya
  estaban declarados fuera de alcance.

Método reproducible (para un refresh futuro): walk de ambos árboles (excluyendo .git,
__pycache__, node_modules), sha256 por fichero, contraste del conjunto de hashes del
canon+kit contra los del ZIP. Doc-only: no toca código ni datos; gates sin cambio.
