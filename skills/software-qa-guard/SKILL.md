---
name: software-qa-guard
version: 0.2.3
description: >-
  Validador transversal QA + Estandarización de estructura +
  Plan de implementación con gestión de mejoras + Procesamiento por lotes
  de documentos densos (DOC-BATCH) + Auditoría UI/UX (QA-VISUAL).
  Funciona de forma genérica en cualquier proyecto.
---
<!-- interop-bootstrap v1 -->
<!-- Gestionado por el kit interop (CONTRACT v2.4 §17). Inyectado/reparado por
     ensure.py --apply-hooks; sobrevive a ediciones de SKILL.md; si se borra, se repara.
     Kit: ~/.agents/interop -->

- Al usar esta skill en un proyecto con kit interop: comprueba el contexto con
  `ensure.py <ruta-del-proyecto>` (o `skill_pointers.py report <ruta>`).
- El estado canon vive en `skill_state/` del proyecto; no reinventar ni duplicar.


## Shared interop contract (canónico)

El canónico es `~/.agents/interop\CONTRACT.md` (SHA256 `5e3f456764faf064007a7c0e4102671075724b0e740c0e80419afe2629e955d9`, v2.11.0). Las copias locales (`docs/interop/shared_contract.md` v1) son FROZEN LEGACY (§9): solo historial; el canónico manda.

- **Estado**: `<proyecto>/skill_state/interop_state.json` (schema `universal-state/2.2`, CONTRACT §1-§2), leído/escrito atómicamente por cualquier skill; propiedad de zona `qa.*` (CONTRACT schema).
- **Handoffs**: evento JSONL append-only en `skill_state/events/` (CONTRACT §1/§3); líneas de auditoría por skill en `skill_state/audits/` (CONTRACT §1). Handoff `qa→mipa→uiux` y rework `qa→mipa→uiux` (CONTRACT §5), cache-first (§5).
- **Locks**: `skill_state/locks/` con timeout 24 h; escrituras destructivas de diseño/estado los requieren (CONTRACT §6).
- **Perfiles**: adendas opcionales por proyecto en `skill_state/profiles/<name>.md` (CONTRACT §4); el contrato nunca referencia un proyecto concreto.
- **SOC gates**: SOC-1 evidencia→hecho, SOC-2 finding→cerrado, SOC-3 sin rollback silencioso (CONTRACT §7).

No divergir del canónico. Para cambiarlo: editar `CONTRACT.md`, bump de versión, actualizar punteros SHA256 y re-verificar con `verify.py`.


# Software QA Guard
**Versión:** 4.5.0
**Alcance:** Cualquier proyecto de software en cualquier ruta.
**Tipo:** Validador QA + Estandarización + Planificador de Implementación + DOC-BATCH + QA-VISUAL
**Changelog v4.5.0: +Token Compression (mirror modules compressed), cross-signal dedup, RSC24-RSC31 optimized (~12% savings)

---

## 1. PROPÓSITO

Validador transversal de prompts QA para proyectos de desarrollo de software.
Asegura que el módulo QA se active con contexto completo y estructura normalizada,
sin contaminación de título de proyecto.

Incluye **detección y corrección de desviaciones de estructura**, un **Planificador
de Implementación**, un **Módulo DOC-BATCH** para procesar documentos densos, y un
**Módulo QA-VISUAL** para auditoría de interfaces UI/UX.

---

## 2. TRIGGER

- **Palabras clave QA:** `qa`, `auditar`, `mejora`, `iterar`
- **Palabras clave estandarización:** `estandariza`, `normaliza`, `limpia estructura`,
  `check estructura`
- **Palabras clave implementación:** `plan`, `planifica`, `implementa`, `fase`,
  `prioriza`, `paquete mejoras`, `mejoras.txt`, `implementar paquete`
- **Palabras clave DOC-BATCH:** `procesar documento`, `batch`, `documentos`,
  `lotes`, `procesar lotes`, `paquete implementaciones`, `documentos densos`
- **Palabras clave QA-VISUAL:** `visual`, `ui`, `ux`, `interfaz`, `diseño`,
  `layout`, `color`, `tipografía`, `audit visual`
- **Palabras clave pre-emptivas (RSC23):** `pre-emptive`, `preventiva`, `anticipa`,
  `pre-ejecución`, `predict defects`, `check pre-vuelo`
- **Palabras clave cross-sync (RSC24):** `sync`, `cross-sync`, `shared-state`,
  `state-sync`, `estado compartido`, `universal_state`
- **Palabras clave cache-sync (RSC27):** `cache`, `shared-context`, `reutiliza`, `caché`, `reutilizar resultado`
- **Palabras clave dirección:** `5-líneas`, `direct`, `dirección`
- **Contexto:** cualquier proyecto con código fuente accesible.
- **Trigger automático post-cambio:** tras implementaciones grandes o cambios
  estructurales significativos, sugerir un check de estandarización.
- **Trigger automático pre-vuelo (RSC23):** tras generar o cargar cualquier plan de
  implementación (§8.5), ejecutar RSC23 antes de la siguiente fase de ejecución.
- **Trigger automático cross-sync (RSC24):** al arrancar cualquier skill que dependa de estado compartido con mipa, o tras completar un módulo QA (RSC9–RSC27); o cuando la palabra clave §2 se detecte.

---

## 3. CONTRATO DE ENTRADA GENÉRICO

El prompt/activación debe contener:

| Campo | Obligatorio | Descripción |
|-------|-------------|-------------|
| `nombre_proyecto` | Sí | Nombre del proyecto |
| `version_proyecto` | Sí | Versión actual |
| `ruta_proyecto` | Sí | Ruta al root del proyecto |
| `stack` | Sí | Stack tecnológico conocido o "desconocido" |
| `acceso_codigo` | Sí | sí / no / limitado |
| `ruta_conocimiento` | No | Ruta al directorio de conocimiento/docs |
| `ruta_mejoras` | No | Ruta al paquete de mejoras (ej: `updates/`) |
| `contenido_raw` | No | Contenido crudo con múltiples implementaciones |
| `capturas_ui` | No | Rutas a capturas de pantalla para auditoría QA-VISUAL |
| `descripcion_ui` | No | Descripción textual de la interfaz para QA-VISUAL |

Si falta ≥1 campo obligatorio, responder con lista de preguntas cerradas y **no**
ejecutar auditoría.

---

## 4. FLUJO DE EJECUCIÓN

### 4.1 Fase 1: Validación QA (guardrail)

1. Verificar que todos los campos obligatorios estén presentes.
2. Validar que `ruta_proyecto` apunta a un directorio real.
3. Comprobar existencia de indicadores de proyecto:
   - `.git/` (si es repo)
   - `requirements.txt` / `package.json` / `Cargo.toml` / etc.
   - Archivos de código fuente (.py, .js, .ts, .rs, etc.)
4. Normalizar la activación con cabecera estandarizada (ver §6).
5. Ofrecer recuperación del último resumen JSON si se retoma una iteración.
6. **No ejecutar** el comité QA completo, solo preparar contexto.

### 4.2 Fase 2: Estandarización de estructura

Tras la validación QA (o como acción standalone), ejecutar el módulo de
estandarización descrito en §7.

### 4.3 Fase 2.5: QA-VISUAL (Auditoría UI/UX)

Si se detectan palabras clave de QA-VISUAL (§2) o se proporcionan `capturas_ui`:

1. Ejecutar auditoría de 12 señales de slop (ver §13).
2. Generar diagnóstico heavy/light/no slop.
3. Aplicar las 5 líneas de dirección de diseño (ver §13.3).
4. Ejecutar los 9 pases secuenciales de UI (ver §13.4).
5. Reportar hallazgos con severidad y recomendaciones.

### 4.4 Fase 1.5: DOC-BATCH (Procesamiento por Lotes de Documentos)

Si el usuario envía contenido bruto con múltiples implementaciones (prompt largo,
documento adjunto, archivo `.txt`/`.md` denso) y se detectan palabras clave de §2,
**antes** de cualquier planificación:

1. **Detectar** si el contenido contiene implementaciones independientes no
   estructuradas (ver §12).
2. **Parsear** el contenido en mejoras individuales con campos normalizados
   (§12.3).
3. **Generar** un plan JSON provisional si no existe plan (§8).
4. **Fusionar** con plan existente si ya hay uno (añadir nuevas mejoras sin
   re-escribir las existentes).
5. **Actualizar** los ficheros brutos marcando implementaciones completadas
   con `✅ IMPLEMENTADA` y eliminando el detalle técnico (ver §12.5).

### 4.5 Fase 3: Planificador de Implementación

Si se detecta `ruta_mejoras` con ficheros de mejoras, o el usuario lo solicita
con las palabras clave de §2:

1. Verificar estructura del paquete de mejoras (ver §8).
2. Si no existe plan de implementación, generarlo (parseo de ficheros brutos
   o contenido procesado por DOC-BATCH).
3. Si existe plan, cargarlo y presentar el estado actual.
4. Determinar siguiente fase basada en dependencias y progreso.

### 4.6 Fase 3.5: Pre-emptive QA (RSC23)

### 4.7 Fase 4: Cross-Sync (RSC24)

Tras completar cualquier módulo QA (RSC9–RSC27), al detectar palabras clave de §2
para sync, o al arrancar una sesión de mipa que requiera estado compartido:

1. Leer `universal_state.json` (crear si no existe con schema `universal-state/2.0`).
2. Verificar schema integrity.
3. Adquirir lock para la zona `qa.*`.
4. Actualizar `qa.version`, `qa.last_module`, `qa.open_findings`, `qa.pending_sync`.
5. Leer `mipa.*` y `project.*` (solo lectura).
6. Escribir zona `qa.*`, actualizar `sync_count`, `last_sync`.
7. Liberar lock.

Antes de ejecutar cualquier fase del plan de implementación, RSC23 se ejecuta
automáticamente sobre el plan completo (§8.5):

1. Evaluar los 6 checks pre-ejecución (RSC23).
2. Veredicto 🔴: **bloquear** — no se ejecuta ninguna fase.
3. Veredicto solo 🟡: **continuar con guardas** — cada hallazgo pasa al tracking de la fase (§8.7).
4. Veredicto limpio: ejecutar la fase determinada en 4.5.4.

### 4.8 Puerta de producción: security-audit (CONTRACT §19)

Antes de declarar «listo para producción», cerrar un plan de mejora o cualquier
revisión pre-release: sqg NO audita seguridad ella misma (§19 — security-audit es
el dueño único del dominio):

1. Invocar `security-audit` con el modo según alcance (guidance / diff review /
   unit review / 6 fases).
2. Enrutar sus findings `confirmed` al registro de mejoras como FQ-#### con evento
   §3 `to: qa` y severidad calibrada (anti-inflación); los `needs_validation` quedan
   como trabajo pendiente con su plan de validación seguro.
3. Problemas de seguridad detectados por otros módulos de sqg: registrar y enrutar a
   security-audit (anti-duplicación §19); nunca auditarlos ni corregirlos aquí.

---

## 5. SALIDA ESPERADA

**Bloque 1 — QA Validation:**

```
## QA GUARD CHECK - {nombre_proyecto}
**Fecha:** {date}
**Estado:** ✅ OK / ⚠️ WARN / 🔴 BLOCKED

### Campos obligatorios
- [x] nombre_proyecto: {valor}
- [x] version_proyecto: {valor}
- [x] ruta_proyecto: {valor}
- [x] stack: {valor}
- [x] acceso_codigo: {valor}
- [ ] campo_faltante: {pregunta}

### Indicadores del proyecto
- [x] .git/ presente
- [ ] requirements.txt / package.json ... no encontrado
```

**Bloque 2 — Project Structure Check:** (ver §7)

**Bloque 3 — QA-VISUAL (si aplicable):** (ver §13)

---

## 6. INTEGRACIÓN CON MÓDULO QA

Una vez validado, activa el módulo QA con los valores parametrizados:
- Sustituir `{{nombre_proyecto}}`, `{{version_proyecto}}`, `{{ruta_proyecto}}`,
  `{{stack}}` en la plantilla.
- No ejecutar el comité QA completo, solo preparar contexto.

---

## 7. MÓDULO DE ESTANDARIZACIÓN DE PROYECTOS

> **Detalle completo:** `references/07-estandarizacion.md` (leer bajo demanda con read_skill).

## 8. MÓDULO DE PLANIFICACIÓN DE IMPLEMENTACIÓN

> **Detalle completo:** `references/08-planificacion.md` (leer bajo demanda con read_skill).

- **Skills temporales (CONTRACT §20):** si este plan requiere una skill efímera, créala solo
  con el doble gate `tmp-<slug>` + `temporary: true` (+ `tmp-expires`) y elimínala al cerrar
  la implementación; nunca dejes una referencia estable a una `tmp-*`.

## 9. NORMALIZACIÓN DE CONTAMINACIÓN DE TÍTULO

- Sustituir referencias hardcodeadas de nombres de proyecto por placeholders `{{nombre_proyecto}}`, `{{version_proyecto}}`, `{{ruta_proyecto}}`.
- Asegurar que el módulo QA sea adaptativo y no contamine otros proyectos.
- Discriminar información útil vs contaminante y absorber el nuevo entorno dinámicamente.

---

## 10. CROSS-PROJECT VALIDATION

Cuando se solicite verificación de varios proyectos:

1. **Consistencia de nombres:** ¿Todos los proyectos con estructura similar tienen nombres de carpetas coherentes?
2. **Ficheros huérfanos:** ¿Hay ficheros en la raíz de workspace que no pertenecen a ningún proyecto?
3. **Duplicados cross-proyecto:** ¿Hay ficheros con mismo contenido en proyectos diferentes?
4. **Consistencia `.gitignore`:** ¿Todos los proyectos tienen `.gitignore` que cubre `build/`, `__pycache__/`?
5. **Consistencia README:** ¿Todos los proyectos tienen `README.md` con formato similar?

---


---


## 11. VERSIONADO

- Módulo QA: versión 3.1.0
- Módulo Estandarización: versión 1.1.0
- Módulo Planificación de Implementación: versión 1.0.0
- Módulo DOC-BATCH: versión 1.0.0
- **Módulo QA-VISUAL: versión 2.0.0 (Nuevo)**
- **Módulo RSC (absorbido de rsc-harness): versión 1.1.0 (RSC23 en v4.1.0)**
- Estructura genérica: versión 1.0.0

---

## 12. MÓDULO DOC-BATCH (Procesamiento por Lotes de Documentos)

> **Detalle completo:** `references/10-doc-batch.md` (leer bajo demanda con read_skill).

## 13. MÓDULO QA-VISUAL — Auditoría UI/UX (Nuevo en v4.0)

> **Detalle completo:** `references/11-qa-visual.md` (leer bajo demanda con read_skill).

## MAPA DE REFERENCIAS (leer bajo demanda)

Los modulos extensos viven en `references/` y se leen con read_skill bajo demanda:

| Fichero | Contenido | Cuando leerlo |
|---------|-----------|----------------|
| references/07-estandarizacion.md | S7 estandarizacion de proyectos | Auditar estructura raiz |
| references/08-planificacion.md | S8 planificador de implementaciones | Planificar mejoras |
| references/10-doc-batch.md | S12 DOC-BATCH | Procesar documentos densos |
| references/11-qa-visual.md | S13 QA-VISUAL | Auditar UI/UX |
| references/12-comite-qa.md | S14 nucleo comite QA | Ejecutar comites |
| references/comite-qa-rsc9-31.md | S14 completo + RSC9-RSC31 | Patrones RSC heredados |

## Módulos runtime (M-Q1..M-Q4)

Implementación ejecutable de `plan_qa.md` bajo `qa/`, reutilizando el núcleo compartido
`interop-kit/contract.py` (vía `qa/_qa_interop.py`) — fuente única de verdad para
estado, eventos, locks, hashes y gate SOC-1.

| Módulo | Archivo | Función |
|--------|---------|---------|
| M-Q1 Finding Registry | `qa/finding_registry.py` | Hallazgos en `<proyecto>/qa/findings.json`: id `FQ-####`, severidad 0-3, repro, `input_hash` sha256; deduplicación idempotente (mismo input → mismo hallazgo); eventos `qa_finding`/`qa_finding_closed` |
| M-Q2 QA-VISUAL + RSC23 | `qa/qa_visual.py` | Consume artefacto UI/UX y valida contra 12 señales S01–S12 sin rediseñar; `verify_artifact` (integridad por hash) y `pre_flight` RSC23 determinista |
| M-Q3 Standardizer | `qa/standardizer.py` | Checks de estructura/reproducibilidad + detección de contaminación en raíz; persiste `qa/structure.json` y emite payload SOC-1 (`modulos:["M-Q3"]`, `hash://`, evidence script) |
| M-Q4 Gatekeeper | `qa/gatekeeper.py` | `done()` solo si pasa todos los gates y los artefactos cambiaron hash respecto al último `qa_done`; lock `qa.done` 24h; bloquea con razones deterministas |

API de uso (proyecto objetivo como argumento `project`):

```python
import sys; sys.path.insert(0, r"<ruta-skill>/software-qa-guard")
from qa import finding_registry, qa_visual, standardizer, gatekeeper

f = finding_registry.record(project, area="ui-ux", summary="Contraste insuficiente",
                            repro="python qa_check.py", severity=2,
                            input_hash="<sha256-del-input>", signal="S03")
qa_visual.visual_check(project)            # señales S01-S12 + pre_flight
r = standardizer.standardize(project)      # estructura + payload SOC-1
d = gatekeeper.done(project, gates_results={...}, artifact_hashes={...})
```

Verificación: `python tests/test_m_q_modules.py` (13/13 OK, proyecto temporal aislado).
Gate transversal: `verify_contract.py --project <ruta>` valida cada finding
(id único `FQ-####`, severidad 0-3, repro no vacío, `input_hash` sha256).

## Interoperabilidad (canónico)
- Contrato canónico: `~/.agents/interop\CONTRACT.md` (v2.11.0)
- Punto único de entrada (§12.1): `python ~/.agents/interop\ensure.py <ruta>` (verify → repara → AGENTS → re-verify).
- Diagnóstico manual (solo troubleshooting): `install.py --project <ruta>` / `verify.py --project <ruta>`.
- Instalar en cualquier proyecto: `python ~/.agents/interop\install.py --project <ruta>`
- Verificar: `python ~/.agents/interop\verify.py --project <ruta>`
- Despliegue automático (recomendado antes de cualquier trabajo de orquestación): `python ~/.agents/interop\ensure.py <ruta>` (CONTRACT v2.4 §12).
- SHA256 CONTRACT.md: `5e3f456764faf064007a7c0e4102671075724b0e740c0e80419afe2629e955d9`
- Copias locales (`shared_contract.md` v1, `docs/interop/`) son LEGACY congelado; el canónico manda.
