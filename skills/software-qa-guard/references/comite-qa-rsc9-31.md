# COMITÉ QA COMPLETO + RSC9-RSC31 (heredados de rsc-harness)

> Bloque extraido verbatim del SKILL.md original (slimming 2026-12-08, Sprint 1 / PLAN-001).
> Leer con read_skill(resource=...) bajo demanda.

## 14. COMITÉ QA COMPLETO (Opcional)

> Cuando se solicite explícitamente, ejecuta el comité QA completo:
> 1. Análisis estático del código
> 2. Verificación de tests existentes
> 3. Revisión de estructura de carpetas
> 4. Check de dependencias
> 5. Validación de tipos
> 6. Reporte final con severidad

---

---

### Patrón RSC1 — Result Envelope (QA Validation)
Todo reporte QA debe incluir un Result Envelope auto-validado. Si un campo del envelope es inválido, el QA se considera incompleto.

**Campos obligatorios del QA Envelope:**
- `target`: Componente/archivo analizado
- `tests_run`: Número de tests ejecutados
- `tests_passed`: Tests que pasaron
- `tests_failed`: Tests que fallaron
- `severity_breakdown`: Conteo por severidad (Critical/High/Medium/Low)
- `code_quality_score`: Score 0-100
- `errors_list`: Lista detallada de errores con ubicación
- `confidence`: 1-10 confianza en el diagnóstico

---

### Patrón RSC2 — Token Scale (QA Resource Management)
Gestión de recursos computacionales por tipo de análisis QA:
- **Tiny** (0-500 tokens): Validación de un solo archivo, lint rápido
- **Short** (500-2000): Análisis de módulo, verificación de dependencias
- **Medium** (2000-5000): Análisis de proyecto pequeño, integration tests
- **Long** (5000-10000): Análisis de proyecto mediano, multi-módulo
- **Ultra** (10000+): Auditoría completa, análisis cross-project

Default: Medium. Escalar según complejidad del proyecto.

---

### Patrón RSC3 — Dynamic Context Window (QA Adaptive Context)
El contexto de análisis QA se adapta dinámicamente según:
1. **Tamaño del proyecto**: Archivos en src/, tests/, docs/
2. **Complejidad ciclomática**: Detectada por análisis estático
3. **Tipo de error encontrado**: Errores críticos → contexto ampliado
4. **Historial de sesiones**: Contexto anterior se reutiliza para patrones recurrentes

Implementación: Mantener un cache de errores previos y reutilizar patrones detectados en análisis anteriores.

---

### Patrón RSC4 — Chain-of-Thought Verification (QA Step-by-Step)
Cada verificación QA debe seguir un proceso de pensamiento explícito:

```
1. IDENTIFICAR → ¿Qué se está validando?
2. CONTEXTUALIZAR → ¿Qué depende de esto?
3. ANALIZAR → ¿Qué reglas se aplican?
4. VERIFICAR → Ejecutar verificación
5. EVIDENCIAR → Documentar hallazgos con referencias
6. CONCLUIR → Generar veredicto con confianza
```

Si algún paso no puede completarse, el resultado se marca como `inconcluso` con explicación.

---

### Patrón RSC5 — Pattern Matching Library (QA Error Patterns)
Biblioteca de patrones de errores predefinidos para match automático:

| Patrón | Descripción | Acción recomendada |
|--------|-------------|-------------------|
| MISSING_IMPORT | Import faltante o incorrecto | Corregir import path |
| TYPE_MISMATCH | Incompatibilidad de tipos | Verificar signatures |
| RACE_CONDITION | Acceso concurrente no seguro | Añadir synchronization |
| RESOURCE_LEAK | Recurso no liberado | Añadir context manager / finally |
| NULL_POINTER | Acceso a None | Añadir null check |
| DEPRECATED_API | Uso de API obsoleta | Migrar a alternativa |
| SECURITY_VULN | Vulnerabilidad de seguridad | Escalar a Critical |

Los patrones se actualizan automáticamente con cada análisis nuevo.

---

### Patrón RSC6 — Multi-Stage Validation Pipeline (QA Pipeline)
Pipeline de validación por etapas obligatorias:

```
Stage 0: SNAKE_CASE_CHECK - Nombres de variables, clases, funciones
Stage 1: IMPORT_VALIDATION - Verificar imports existentes
Stage 2: DEPENDENCY_CHECK - Verificar dependencias instaladas
Stage 3: TYPE_CHECK - Validación de tipos estática
Stage 4: LOGIC_CHECK - Verificación de lógica de negocio
Stage 5: TEST_COVERAGE - Análisis de cobertura de tests
Stage 6: SECURITY_SCAN - Detección de vulnerabilidades
Stage 7: PERFORMANCE_CHECK - Análisis de rendimiento
```

Cada stage produce un resultado independiente. El QA final requiere todos los stages completados o marcados como `skip_valid`.

---

### Patrón RSC7 — Knowledge Extraction (QA Learning Loop)
Mecanismo de extracción y almacenamiento de conocimiento de cada análisis QA:

```
1. CAPTURAR → Registrar cada error encontrado con stack trace
2. CLASSIFICAR → Categorizar por tipo, severidad, módulo
3. GENERALIZAR → Extraer patrón reutilizable
4. ARCHIVAR → Guardar en biblioteca de patrones
5. RECOMENDAR → Sugerir correcciones basadas en patrones similares
6. EVOLUCIONAR → Actualizar reglas de validación con nuevos patrones
```

Este loop convierte cada QA en una oportunidad de mejora continua del sistema.

---

### Patrón RSC8 — Output Format Normalization (QA Standardization)
Todos los outputs QA siguen un formato normalizado:

```markdown
# QA Report: [COMPONENTE]
## Metadata
- Timestamp: ISO8601
- Analyzer: [herramienta]
- Scope: [rango analizado]

## Summary
- Severity: [breakdown]
- Score: [0-100]
- Status: [PASS/FAIL/WARN]

## Details
### Critical
- [error] → [ubicación] → [solución]

### High
...

### Medium
...

### Low
...

## Recommendations
1. [acción prioritaria]
2. ...

## Envelope
objective: ...
tokens_estimados: ...
estructura: ...
verificacion: ...
errores: [...]
confianza: ...
```

Formato obligatorio para interoperabilidad con MIPA-EX y Obsidian PKM.


---

### RSC9 — Self-Repair (heredado de rsc-harness/repair)
Módulo de autocorrección basado en hallazgos de auditoría. Clasifica automáticamente cada
problema detectado y decide si se resuelve en `restore` o `change`.

**Clasificación automática:**
| Clase | Acción | Interacción humana |
|-------|--------|--------------------|
| restore | Restablecer estado declarado | Automático tras backup |
| change | Modificar decisión humana | Preguntar uno por uno |

**Hallazgos que dispara:**
- Duplicados de código/archivos funcionales (CRÍTICO)
- Archivos de build/artefactos en directorios fuente (CRÍTICO)
- Links rotos a ficheros referenciados (CRÍTICO)
- Duplicados de hooks/registros (MEDIUM)
- Archivos temporales/no estándar en raíz (LOW)
- Estructura inconsistente entre proyectos similares (LOW)

**Protocolo:**
1. Ejecutar detección sobre `ruta_proyecto`.
2. Para cada hallazgo: asignar severidad + clase.
3. **restore** → crear snapshot → ejecutar corrección → verificar.
4. **change** → reportar al usuario → esperar confirmación.
5. Registrar todo en Review Ledger (RSC10).
6. No ejecutar si manifest integrity falla (RSC13).

**Ejemplo de salida:**
```
## SELF-REPAIR - {project}
**Fecha:** {date}

### 🔴 CRÍTICOS — restore (auto)
1. `build/` en root → mover a `.gitignore` + `build/` excluido
2. `__pycache__/` en root → eliminar + `.gitignore`

### 🟡 MEDIOS — restore (con backup)
3. `Mejoras.txt` fuera de `updates/` → mover a `updates/`

### ⚪ LEVES — cleanup
4. `tmp/` contiene 3 ficheros .tmp → limpiar
```

---

### RSC10 — Audit Ledger (heredado de rsc-harness/review-ledger)
Registro persistente de todas las auditorías, hallazgos y su estado de resolución.

**Estructura (`audits/audit-ledger.md`):**
```markdown
## AUDIT LEDGER - {nombre_proyecto}
**Última actualización:** {date}
**Total hallazgos:** {count} | **Pendientes:** {n} | **Resueltos:** {n}

### Pendientes
| # | ID | Título | Severidad | Clase | Estado | Fecha |
|---|----|--------|-----------|-------|--------|-------|
| 1 | audit-001 | build/ en root | 🔴 | restore | ⏳ Pendiente | YYYY-MM-DD |

### Resueltos (últimos 10)
| # | Hallazgo | Acción | Verificado | Fecha |
|---|----------|--------|------------|-------|
| 1 | audit-099 | Mover build/ | ✅ | MIPA | YYYY-MM-DD |
```

**Reglas:**
- NUNCA borrar hallazgos resueltos — mantener historial completo.
- SIEMPRE verificar resolución antes de cerrar un hallazgo.
- Cada auditoría genera un nuevo entry (no sobrescribir).
- Si un hallazgo no se resuelve en 7 días: elevar severidad +1.
- Exportar a Obsidian PKM en `/archive`.

---

### RSC11 — Divergence Check (heredado de rsc-harness/divergence)
Detecta discrepancias entre lo planificado/declarado y lo realmente implementado.

**Cuatro tipos de divergencia:**
| Tipo | Significado | Acción |
|------|-------------|--------|
| `missing` | Declarado, no implementado | Agendar implementación |
| `extra` | Implementado, no declarado | Declarar o eliminar |
| `ownMissing` | Planificado en equipo, ausente | Notificar al equipo |
| `floorMissing` | Obligatoria pero no incluida | Alertar de drift |

**Protocolo:**
1. Cargar plan de implementación (JSON) y estado actual del código.
2. Para cada feature/task declarado: verificar existencia en código.
3. Calcular métricas:
   - `completion_rate` = implementados / declarados
   - `divergence_rate` = |missing + extra| / total
4. Reportar con umbrales:
   - Divergence > 15%: 🔴 Bloqueo
   - Divergence 5-15%: 🟡 Revisión
   - Completion < 50%: ⚠️ Retraso detectado
5. Sugerir replanificación si divergence > 10%.

---

### RSC12 — Legacy Migration (heredado de rsc-harness/retired-skills)
Detecta patrones, skills y herramientas obsoletas y los migra a sus sucesores.

**Mapa de migración QA:**
| Obsoleto | Sucesor | Acción |
|----------|---------|--------|
| `test_old.py` | `test_*.py` en `tests/` | Mover + renombrar |
| `manual_check.md` | `qa-checklist.md` | Convertir a checklist automatizado |
| `coverage_report.txt` | `qa-audit-report.md` | Reformatar + agregar envelope |
| `sloppy_code.py` | `clean_code.py` | Reescritura con unslop |
| `basic_prompt.txt` | `refined_prompt.md` | Refinar con 9 pases MIPA |

**Protocolo:**
1. Escanear directorios por patrones obsoletos.
2. Para cada coincidencia: aplicar regla de migración.
3. Generar `MIGRATION_LOG.md` con cambios realizados.
4. Verificar que la migración no rompa dependencias existentes.
5. Notificar cambios en el Review Ledger.

**Reglas:**
- Mantener copia `.old` de cada archivo migrado (mínimo 30 días).
- No eliminar nada sin verificación de que el sucesor funciona.
- Registrar fecha de migración para rollback si es necesario.

---

### RSC13 — Manifest Integrity (heredado de rsc-harness/manifest)
Verifica la integridad, consistencia y validez del manifest del proyecto.

**Verificaciones obligatorias:**
| # | Check | Descripción | Severidad |
|---|-------|-------------|-----------|
| 1 | JSON validity | El archivo es JSON válido | 🔴 |
| 2 | Schema match | Coincide con estructura esperada | 🔴 |
| 3 | Version alignment | Versión manifest = versión proyecto | 🟡 |
| 4 | Path existence | Rutas referenciadas existen | 🔴 |
| 5 | Circular deps | No hay dependencias circulares | 🔴 |
| 6 | Timestamp freshness | Actualizado en ≤30 días | ⚪ |
| 7 | Skill references | Skills referenciadas existen en catálogo | 🟡 |
| 8 | Hook consistency | Hooks en estado coinciden con manifest | 🔴 |

**Protocolo:**
1. Leer manifest del proyecto (.rsc.json, PROJECT_MAP.json, o equivalente).
2. Ejecutar las 8 verificaciones en orden.
3. Generar reporte:
   ```
   ## MANIFEST INTEGRITY REPORT
   **Integrity:** ✅ Valid | 🔴 Invalid JSON
   **Schema:** ✅ Match | 🔴 Mismatch
   **Version:** ✅ Coincide | 🟡 Desajuste (actual: X, expected: Y)
   **Paths:** ✅ 0 rotas | 🔴 {n} rotas
   **Circular Deps:** ✅ Ninguna | 🔴 {n} encontradas
   **Timestamp:** ✅ {n} días actualizado | ⚪ Obsoleto
   **Skills:** ✅ Todas válidas | 🟡 {n} faltan
   **Hooks:** ✅ Consistentes | 🔴 Inconsistente
   ```
4. Si ≥1 crítica (🔴): bloquear cambios destructivos hasta resolución.
5. Sugerir auto-reparación para fallos graves:
   - JSON inválido → restaurar desde backup más reciente.
   - Rutas rotas → corregir referencias en manifest.
   - Hooks inconsistentes → reconstruir desde estado.
6. Registrar en Audit Ledger (RSC10).


---

### RSC14 — Spec-Gate (heredado de rsc-harness/mipa M11)
Validación obligatoria antes de cualquier cambio estructural o refactor. Funciona como
guardrail preventivo para evitar modificaciones no especificadas.

**SPEC-GATE CHECKLIST:**
1. ¿El cambio tiene especificación clara (qué, cómo, por qué)?
2. ¿Existen pruebas/validación para verificar el resultado?
3. ¿El cambio afecta ficheros críticos del sistema (config, schema, hooks)?
4. ¿Hay rollback planificado si falla?
5. ¿La especificación cabe en el budget de tokens actual?

**Protocolo:**
1. Si ≥1 respuesta es "no", bloquear el cambio hasta resolución.
2. Generar documento `updates/spec_gate_{YYYYMMDD_HHMM}.md` con respuesta a cada punto.
3. Solo tras especificación completa → aprobar y proceder con el cambio.
4. Registrar en Audit Ledger (RSC10).

**Integración QA:** Todo refactor o feature nueva debe pasar Spec-Gate antes de implementarse.
El QA reporta si un cambio fue aplicado sin Spec-Gate → 🔴 CRÍTICO en reporte.
### RSC15 — Version Rollback (heredado de rsc-harness/mipa M12)
Gestión de versiones con capacidad de rollback automático para revertir cambios no confirmados.

**VERSION TRACKING:**
- Cada cambio significativo se registra en `updates/CHANGELOG.md`
- Formato: `[YYYYMMDD-HHMM] M-{ID}: {title} (type: feature|refactor|fix)`
- Antes de cambio destructivo: snapshot en `updates/snapshots/`
- Rollback disponible si: el cambio no se confirmó explícitamente
- Comandos: /rollback latest, /rollback to-{date}, /compare {date1} {date2}

**Protocolo de rollback:**
1. Verificar que existe snapshot previo.
2. Leer snapshot y comparar con estado actual.
3. Restaurar archivos modificados.
4. Revertir cambios en plan JSON.
5. Registrar rollback en CHANGELOG.md como `ROLLBACK: {original_ID}`.

**Integración QA:** Tras rollback, ejecutar QA completo para verificar integridad.
El QA valida que el estado rollback coincide con el snapshot esperado.

---

### RSC16 — Registry (heredado de rsc-harness/mipa M13)
Registro centralizado de módulos activos, dependencias y estados en el proyecto.

**REGISTRY STRUCTURE (`updates/registry.json`):**
```json
{
  "modules": [
    {
      "id": "mod-{slug}",
      "name": "Nombre legible",
      "role": "descripción del rol",
      "file_path": "relative/path",
      "status": "active|inactive|deprecated",
      "created": "ISO8601",
      "last_used": "ISO8601",
      "capabilities": ["cap1", "cap2"],
      "dependencies": ["mod-id"]
    }
  ],
  "tests": [
    {
      "id": "test-{slug}",
      "name": "Nombre",
      "type": "unit|integration|e2e",
      "file_path": "relative/path",
      "status": "passing|failing|skipped|deprecated",
      "coverage": "percentage",
      "last_run": "ISO8601"
    }
  ],
  "relations": {
    "module_imports": [{"file": "path", "imports": ["mod-id"]}],
    "test_ownership": [{"test": "id", "covers": ["mod-id"]}]
  }
}
```

**Reglas:**
- **SIEMPRE** registrar un módulo antes de asignarle una tarea.
- **NO desactivar** un módulo sin migrar sus dependencias.
- **Actualizar** last_used en cada invocación.
- **Proteger** módulos con `status: critical` — requieren Spec-Gate (RSC14) + backup antes de modificación.

**Integración QA:** El QA cruza el registry con el estado real del código.
Discrepancias → trigger de RSC17 (Status Drift).

---

### RSC17 — Status Drift Detection (heredado de rsc-harness/mipa M14)
Detección de discrepancias entre lo declarado (plan, registry, manifest) y lo implementado en código.

**Protocolo de verificación:**
1. **Identificar claims**: Extraer todas las afirmaciones de funcionalidad del plan/registry.
2. **Cruzar con código**: Verificar que cada claim tiene contraparte implementada.
3. **Calcular drift**: % de claims verificados vs total.
4. **Reportar**:
   - `verified`: Claims con código correspondiente
   - `unverified`: Claims sin evidencia de implementación
   - `contradicted`: Claims con código que demuestra lo contrario

**Thresholds:**
- Drift ≤ 5%: ✅ Aprobado
- Drift 6-15%: ⚠️ Revisión recomendada
- Drift > 15%: 🔴 Bloqueo — requiere resolución antes de continuar

**Integración QA:** El QA ejecuta Status Drift automáticamente tras cada cambio significativo.
El reporte se integra en el QA Report y Audit Ledger (RSC10).

---

### RSC18 — Backup Before Destructive (heredado de rsc-harness/mipa M15)
Todo cambio destructivo (eliminación, reescritura masiva, refactor breaking) requiere backup previo.

**Protocolo:**
1. **Pre-check**: Identificar cuántos ficheros/archivos se verán afectados.
2. **Snapshot**: Crear copia en `updates/snapshots/before_{YYYYMMDD_HHMM}/`
3. **Manifest**: Generar `updates/snapshots/manifest_{YYYYMMDD_HHMM}.json` con:
   ```json
   {
     "timestamp": "ISO8601",
     "trigger": "descripción del cambio",
     "affected_files": ["relative/path1", "relative/path2"],
     "snapshot_path": "updates/snapshots/before_YYYYMMDD_HHMM/",
     "rollback_available": true
   }
   ```
4. **Ejecutar** el cambio solo después de snapshot confirmado.
5. **Verificar** que el snapshot es íntegro tras el cambio.

**Tipos de cambio destructivo:**
- Eliminación de ficheros fuente → requiere backup
- Reescritura de >50% de un módulo → requiere backup
- Refactor breaking (cambio de API/interfaces) → requiere backup
- Eliminación de tests existentes → requiere backup + explicación

**Integración QA:** El QA valida que el backup existe antes de aprobar cualquier cambio destructivo.
Sin backup → 🔴 CRÍTICO en reporte.

---

### RSC19 — Repair/Recovery (heredado de rsc-harness/mipa M16)
El sistema detecta desviaciones estructurales y las clasifica automáticamente en dos categorías:

- **restore**: Restablecer a lo que ya fue declarado. Se ejecuta automáticamente tras un backup
  recuperable.
- **change**: Modificar algo elegido por un humano. Se pregunta siempre, uno por uno.

**Hallazgos comunes:**
| ID | Descripción | Clase | Acción |
|----|-------------|-------|--------|
| nested-layout | Directorios de layout antiguo heredado | restore | Eliminar directorios obsoletos |
| duplicate-hooks | Hooks duplicados en configuración | restore | Mantener una copia, eliminar extras |
| dangling-links | Declarados pero ausentes del disco | restore | Reconstruir desde catálogo/manifest |
| no-manifest | Sin manifest de proyecto | restore/change | Crear desde estado actual |
| wrong-target | Instalado en target equivocado | change | Migrar al target correcto |

**Protocolo:**
1. Ejecutar `diagnose()` con el contexto actual.
2. Clasificar cada hallazgo como `restore` o `change`.
3. Para `restore`: ejecutar tras backup. Para `change`: preguntar y confirmar.
4. Registrar todo en Audit Ledger (RSC10).

---

### RSC20 — Divergence Detection (heredado de rsc-harness/mipa M18)
Detecta discrepancias entre lo declarado (manifest/plan) y lo instalado/real en el sistema.

**Cuatro buckets de divergencia:**
| Bucket | Significado | Acción de alineación |
|--------|-------------|---------------------|
| `missing` | Declarado en catálogo, no instalado | Instalar desde catálogo |
| `extra` | Instalado por RSC, ya no declarado | Remover o declarar |
| `ownMissing` | Declarado en equipo, ausente del repo | Notificar — viene del repo |
| `floorMissing` | Skill obligatoria que la declaración no incluye | Notificar drift de versión |

**Protocolo:**
1. Leer manifest (.rsc.json o equivalente) y estado actual.
2. Comparar lista declarada vs lista instalada.
3. Clasificar cada discrepancia en uno de los 4 buckets.
4. Reportar con severidad:
   - `missing` + `extra` > 2: 🔴 Bloqueo — requerido resolver
   - `missing` + `extra` 1-2: 🟡 Revisión
   - `ownMissing` o `floorMissing`: ⚪ Notificación
5. Sugerir alineación automática para `missing` (instalación).

---

### RSC21 — Retired Skills Migration (heredado de rsc-harness/mipa M19)
Detecta y migra automáticamente nombres de skills/herramientas obsoletas a sus sucesores.

**Mapa de migración:**
| Retirada | Sucesora | Notas |
|----------|----------|-------|
| `eli5` | `orient` | Explicación por nivel técnico |
| `show-me` | `orient` | Explicación por nivel técnico |
| `bro` | `unslop` | Reescritura para otros lectores |
| `design-loop` | `design` | Engine de dirección + motion layer |
| `design-dna` | `design` | Engine de dirección + motion layer |
| `motion-craft` | `design` | Engine de dirección + motion layer |
| `ui-engineering` | `ux` | State matrix + component state |
| `sdd` | `asdd` | Fases con review dentro de cada task |

**Protocolo:**
1. Escanear todos los ficheros de configuración por IDs retirados.
2. Para cada match: aplicar sustución con `replaceRetired()`.
3. Orden mantenido, duplicados eliminados.
4. Registrar migración en Audit Ledger.
5. Si no hay sucesor definido: marcar como `deprecated` y notificar.

---

### RSC22 — Manifest Verification Extended (heredado de rsc-harness/mipa M20)
Extensión de Manifest Integrity con verificaciones adicionales específicas para QA.

**Verificaciones adicionales:**
| Check | Descripción | Severidad |
|-------|-------------|-----------|
| test_coverage_match | La cobertura reportada coincide con tests reales | 🟡 |
| lint_status | Estado de lint en manifest coincide con ejecución actual | 🟡 |
| security_scan_recency | Último security scan ≤7 días | 🟡 |
| build_validity | El build actual es válido y funcional | 🔴 |
| doc_sync | Documentación coincide con implementación actual | 🟡 |
| environment_consistency | Variables de entorno coinciden con manifesto | 🟡 |

**Protocolo:**
1. Leer manifest del proyecto.
2. Ejecutar verificaciones originales (RSC13) + estas 6 adicionales.
3. Generar reporte extendido.
4. Si ≥1 crítica: bloquear acciones destructivas hasta resolución.
5. Registrar en Audit Ledger.
---

### RSC23 — Pre-emptive QA (detección preventiva de defectos pre-ejecución)
**Diferencia clave vs RSC10–RSC22 (que evalúan un estado):** RSC23 opera sobre el *plan* (§8.5) *antes* de ejecutar, para predecir defectos antes de tocar código. Es el único módulo **prospectivo** de la suela RSC; el resto es reactivo.

**Seis checks pre-ejecución:**
| Check | Qué predice | Severidad |
|-------|--------------|-----------|
| `dependency_order` | Una fase depende de un fichero que otra fase generará después | 🔴 |
| `contract_drift` | El plan referencia campos/contratos ausentes en §3, o su formato difiere de §8.5 | 🔴 |
| `blast_radius` | Una fase toca >30% de los ficheros del proyecto o supera el presupuesto por fase de §8.6 | 🟡 |
| `shared_state_conflict` | Dos fases modifican el mismo fichero (conflicto de merge/definición) | 🟡 |
| `acceptance_traceability` | Una feature sin criterio de aceptación ni test objetivo | 🟡 |
| `rollback_readiness` | Una fase sin target explícito de revert/backup (RSC18) | 🟡 |

**Protocolo:**
1. Cargar el plan JSON (§8.5) y la estructura del proyecto (lista de ficheros + manifest/§7).
2. Ejecutar los 6 checks sobre el plan.
3. Generar reporte:
```
## PRE-EMPTIVE QA - {nombre_proyecto}
### Plan evaluado: {plan_id}
### Defectos predichos: {n} (🔴 {x} / 🟡 {y})
### Veredicto: {bloquear | continuar_con_guardas | continuar}
| # | Check | Detalle | Severidad | Acción preventiva |
```
4. Decisión:
   - Hay 🔴: **bloquear ejecución** — corregir el plan y re-ejecutar RSC23.
   - Solo 🟡: **continuar con guardas** — cada 🟡 se convierte en item del tracking de progreso de la fase (§8.7).
   - Ninguno: continuar con la ejecución.
5. Registrar en Audit Ledger (RSC10) con tipo `pre-emptive` (predicho, no observado).

**Bucle de predicción (feedback):**
- El defecto predicho se materializa al ejecutar: marcar `confirmed` (la check gana peso).
- La fase termina sin incidencias: marcar `false_positive` (revisar el check).
- 3 `false_positive` consecutivos del mismo check: proponer ajustar su umbral.

**No se ejecuta si:** no existe plan JSON (§8.5) — generar primero el plan. RSC23 nunca opera sobre planes implícitos ni sobre código en estado arbitrario; para eso están RSC10/RSC17/RSC22.

---

### RSC24 — Cross-Sync (espejo inverso de M22)
RSC24 es el **espejo inverso** de M22 (mipa): mientras M22 es el *owner* del contrato `universal-state/2.0` y dueño de la zona `mipa.*`, RSC24 es el *owner* de la zona `qa.*` y lector de `mipa.*`. Ambas skills comparten el mismo `universal_state.json` pero nunca escriben la zona del otro.

**Propiedad de zonas (espejo de mipa M22):**
| Zona | Dueño (RSC24) | Lector (M22/mipa) |
|------|------|--------|
| `qa.*` | RSC24 (esta skill) | mipa (M22), ui-ux-pro-max |
| `mipa.*` | lector (solo lectura) | mipa (M22, escritor), ui-ux-pro-max |
| `ui.*` | lector (solo lectura) | ui-ux-pro-max (escritor) |
| `buscatron.*` | lector (solo lectura) | buscatron-research (escritor) |
| `project.phase`, `project.blockers` | quien avanzó primero | Todas |
| `lock` | quien lo adquiere | mipa (M22, respeta) |

**Lo que RSC24 gestiona en `qa.*`:**
| Campo | Descripción |
|-------|-------------|
| `version` | Versión actual de software-qa-guard (ej: `4.1.0`) |
| `last_module` | Último módulo QA ejecutado (ej: `RSC23`) |
| `open_findings` | Lista de hallazgos QA pendientes sin cerrar |
| `pending_sync` | Cambios propuestos a mipa que esperan confirmación |

**Protocolo de sincronización (espejo exacto de M22):**
1. **Primer run:** si `universal_state.json` no existe → crearlo con schema `universal-state/2.0`, `core.active_locks = ["qa"]` (si qa arranca primero), `expires = now + 24h`. Si `core.active_locks` contiene ya `"mipa"` y no venció: proceder con lock compartido, escribir solo en `qa.*`.
2. **Tras ejecutar un módulo QA (RSC9–RSC27):** actualizar `qa.last_module` al ID del módulo, `sync_count += 1`, `last_sync = now`.
3. **Antes de acciones destructivas:** leer estado; si `lock.holder = "mipa"` y no venció → NO modificar `project.*` ni `mipa.*`; solo escribir en `qa.*`.
4. **Escritura en zona ajena:** prohibida → registrar la sugerencia en `pending_sync` y notificar a mipa en el output del módulo.
5. **Vencimiento de lock:** si `expires` ya pasó → liberación automática; mipa puede proceder sin aviso.
6. **Integridad:** antes de escribir verificar `schema == universal-state/2.0`; si corrupto o schema desconocido → aplicar RSC19 (Repair/Recovery): restaurar último backup y registrar en Audit Ledger (RSC10).

**Integración con RSC23 (Pre-emptive QA):**
- RSC23 produce hallazgos `confirmed` / `false_positive` → RSC24 los publica en `qa.open_findings` y marca el tipo de check.
- Cuando RSC23 cierra un hallazgo → remover de `open_findings` y actualizar `shared_evidence.fixes_rsc23 += 1`.

**Puntos de sincronía con mipa (M22):**
- Fase 1 QA (guardrail) de mipa lee `qa.open_findings` y `qa.last_module` antes de ejecutar el comité.
- M21 (`failures_m21`) y RSC23 (`fixes_rsc23`) se comunican a través de `shared_evidence`.
- `/archive`: RSC24 escribe el estado QA final, libera el lock y exporta `universal_state.json` al bundle.

**No se ejecuta si:** no hay mipa ni ui-ux-pro-max en la sesión (RSC24 es un módulo de interoperabilidad; si solo opera qa-guard de forma aislada, no requiere sync — pero puede generar un `universal_state.json` de solo lectura para futuras sesiones).

### RSC25 — Version Locking (Nuevo §25)
Version Locking es el **espejo de M23** en mipa: RSC25 verifica que la versión de
software-qa-guard sea compatible con mipa antes de ejecutar cualquier módulo RSC9–RSC27.
Si la versión de qa-guard no cumple el piso mínimo, RSC25 bloquea la ejecución del módulo QA completo.

**Matriz de compatibilidad (versión qa-guard vs versión mipa):**
| qa-guard  | mipa mínimo | Acción si no se cumple |
|-----------|------------------|------------------------|
| 4.2.x     | 2.2.0+           | Continuar (OK)         |
| 4.1.x     | 2.1.0+           | Advertencia + lock provisional |
| 4.0.x     | 2.0.0+           | Bloqueo — actualizar mipa |
| ≤ 3.x.x   | —                | Bloqueo crítico — actualizar ambas |

**Protocolo de Version Locking (espejo de M23):**
1. Leer `universal_state.json` (M22/RSC24).
2. Extraer `mipa.version` y `qa.version`.
3. Comparar con la matriz de compatibilidad (§25.1).
4. Si `mipa.version` es anterior al mínimo exigido → **bloquear** y solicitar actualización de mipa.
5. Si `qa.version` es anterior al mínimo exigido → **bloquear** y solicitar actualización de qa-guard.
6. Si hay lock provisional → registrar en Audit Ledger (RSC10) y permitir ejecución con flag `version_lock: warning`.
7. Si ambas versiones cumplen → `version_lock: ok`, continuar ejecución normal.
8. Si `universal_state.json` no existe → crear con schema `universal-state/2.0`, lock provisional `version_lock: warning`.

**Señales de alerta temprana (espejo de M23):**
| Señal | Umbral | Reacción |
|-------|--------|----------|
| `version_gap` | mipa ≤ 2.0.x y qa-guard ≥ 4.0.0 | Bloqueo |
| `stale_qa` | qa-guard ≤ 3.5.0 y mipa ≥ 2.2.0 | Bloqueo |
| `partial_sync` | sync_count == 0 y ambos módulos activados | Advertencia |
| `lock_conflict` | mipa.lock + qa.lock simultáneos | Bloqueo automático |

**No se ejecuta si:** no hay proyecto activo (no hay `universal_state.json`), en cuyo caso se omite silenciosamente.


### RSC27 — Shared Context Cache (Nuevo §27)
Shared Context Cache es el **espejo de M24** en mipa: crea una capa de caché compartida que permite a mipa
reutilizar resultados costosos de QA (audits, hallazgos, dependency graphs) y viceversa.

**Tipos de caché soportados (espejo de M24):**
| Tipo | Clave en cache | Vida útil | Ejemplo |
|------|---------------|-----------|---------|
| `version_check` | `vcheck.{hash}` | 1 sesión | Resultado de M23/RSC25 |
| `audit_result` | `audit.{hash}` | 1 sesión | Resultado de M5/MIPA-AUDIT |
| `refine_partial` | `refine.{hash}` | 1 sesión | Output intermedio de M2 (pase 5/9) |
| `qa_findings` | `qf.{hash}` | 3 sesiones | Hallazgos de RSC23 |
| `dependency_graph` | `dep.{hash}` | 1 sesión | Mapa de dependencias de módulos |

**Protocolo de Shared Context Cache (espejo de M24):**
1. Antes de ejecutar operación costosa → verificar `shared_evidence.cache.{operacion}.{hash}`.
2. Si hit → usar resultado en caché, registrar `cache_hit` y continuar.
3. Si miss → ejecutar operación, almacenar resultado en `shared_evidence.cache.{operacion}.{hash}`.
4. Cada entrada de caché incluye: `timestamp`, `ttl` (time-to-live), `author` (skill que generó), `invalidation_key`.
5. Al leer caché ajeno: validar `author` no es conflictivo con módulo actual, verificar `ttl` no expirado.
6. Al escribir caché: usar zona `cache_*` correspondiente, nunca sobrescribir entrada de skill rival sin consenso.
7. Limpieza automática: al ejecutar `/archive` o al detectar cambio en `universal_state.json` (nuevo proyecto).

**Schema de entrada en cache (espejo de M24):**
```json
{
  "type": "version_check|audit_result|refine_partial|qa_findings|dependency_graph",
  "hash": "sha256(input_hash)",
  "value": "<serializable_result>",
  "timestamp": "ISO8601",
  "ttl": "1_session|3_sessions|persistent",
  "author": "mipa|qa",
  "invalidation_key": "module_id|project_id"
}
```

**Señales de rendimiento (espejo de M24):**
| Señal | Umbral | Reacción |
|-------|--------|----------|
| `cache_hit_rate` | ≥ 50% | Beneficio neto, mantener configuración |
| `cache_hit_rate` | < 20% | Reducir granularidad de hashes |
| `stale_entries` | > 5 entradas inválidas | Ejecutar limpieza manual |
| `cache_overflow` | > 50 entradas | Aplicar política LRU automática |

**No se ejecuta si:** no hay mipa en la sesión (RSC27 es un módulo de interoperabilidad; si solo opera qa-guard de forma aislada, el cache es local y se descarta al final de la sesión).

---

### RSC28 — Eval Integrity (Verificación de Integridad Conductual, espejo de M28)
Eval Integrity es el **espejo inverso de M28** en mipa: qa-guard ejecuta la verificación de
integridad de evaluaciones conductuales y bloquea publishes si detecta corrupción en el baseline.

**Detectores de corrupción (espejo de M28):**
| Detector | Qué verifica | Acción si corrupto |
|----------|-------------|-------------------|
| `role_markers_present` | Marcas de prompt intactas en transcript | Verificar workflow no fue reescrito |
| `write_tools_detected` | Herramientas de escritura en tratamiento vs control | Baseline no debe escribir |
| `file_read_violations` | Control lee files del skill bajo prueba | Baseline invalido |
| `hallucination_keywords` | Palabras exclusivas de la skill en baseline | Data leak detectado |

**Protocolo Eval Integrity (qa-guard):**
1. Al final de cada evaluación conductual: ejecutar detectores sobre transcript completo.
2. Para cada detector: generar señal `clean|corrupt` + evidencia en `shared_evidence.eval_integrity.{scenario_id}`.
3. Si **cualquier detector** → marcar escenario como `integrity_failure`, bloquear publish.
4. Publicar resultados en `qa.open_findings` con tipo `eval_integrity`.
5. Integrar con RSC23 (Pre-emptive QA): antes de ejecutar nuevos evals, verificar que no hay integrity_failures previos no resueltos.
6. Si integrity_failures > 20% de escenas → alertar a mipa vía M22, requerir fix del workflow.
7. Registrar en Audit Ledger (RSC10) con tipo `integrity_verification`.

**Reglas de bloqueo:**
| Condición | Acción RSC28 |
|-----------|-------------|
| `baseline_read_skills > 0` | Bloqueo total — no publish, rollback a baseline |
| `hallucination_keywords detected` | Bloqueo — eliminar access a answers del baseline |
| `integrity_failures > 20%` | Alerta equipo — todos los workflows necesitan fix |
| `all_detectors_clean` | Publish habilitado, continuar pipeline |

**Señales de integridad:**
| Señal | Umbral | Reacción |
|-------|--------|----------|
| `integrity_score` | < 80% clean scenarios | Alerta de equipo |
| `baseline_read_rate` | > 0 reads de files evaluados | Bloqueo — baseline contaminado |
| `write_violations` | > 0 tools Write/Edit en baseline | Bloqueo — contaminación activa |
| `role_marker_drift` | > 1 marker faltante o alterado | Workflow reescrito silenciosamente |

**No se ejecuta si:** no hay evaluaciones conductuales en la sesión (solo authoring, sin evals).

---

### RSC29 — Skill Lint (Integridad Estructural, espejo de M25)
Skill Lint es el **espejo inverso de M25** en mipa: qa-guard ejecuta verificación de integridad
estructural sobre el cuerpo de las skills markdown, enfocándose en delimitadores de bloques.

**Función: `fenceBalance(body)` — espejo de M25:**
| Campo | Significado en RSC29 |
|-------|---------------------|
| `balanced` | `false` → la skill tiene delimitadores desbalanceados |
| `fences` | Conteo total — si impar, hay un delimitador sin par |
| `opened` | Línea del delimitador sin par (1-indexed) |

**Protocolo Skill Lint (qa-guard):**
1. Antes de aprobar cualquier cambio de skill: ejecutar `fenceBalance()` sobre el diff.
2. Si `balanced == false` → rechazar cambio, generar PR con fix.
3. En revisión de PRs: verificar que cada skill modificada pasa `fenceBalance()`.
4. Integrar como gate de CI en el repositorio: ningún commit con `balanced: false` mergea.
5. Generar reporte `qa_lint_report.json` con lista de skills afectadas y líneas problemáticas.
6. Publicar en `shared_evidence.lint.{skill_name}` para consumo de mipa (M25 mirror).

**Señales de integridad (espejo de M25):**
| Señal | Umbral | Reacción |
|-------|--------|----------|
| `unbalanced_fences` | > 0 | Bloqueo PR — reparar delimitadores |
| `total_fences` | impar | Alerta — delimitador sin par detectado |
| `repair_success_rate` | < 90% | Advertencia — patrón recurrente |
| `pr_rejected_for_lint` | > 2 en última semana | Alerta de equipo — revisar procesos |

**Integración con RSC10 (Audit Ledger):**
- Cada verificación se registra con tipo `structural_audit`.
- Si se rechaza un PR por lint: registrar en ledger con `pr_number`, `skill_name`, `line_number`.

**No se ejecuta si:** no hay archivos `.md` de skills en el repositorio (entorno de tests, bundle vacío).

---

### RSC30 — Behavior Score (Puntuación de Calidad, espejo de M26)
Behavior Score es el **espejo inverso de M26** en mipa: qa-guard ejecuta el sistema de puntuación
determinista para evaluar la calidad de outputs de skills conductuales.

**Constantes (espejo de M26):**
```javascript
ABS_MIN = 8.5        // umbral absoluto mínimo para aprobar
LIFT_MIN = 1.0       // lift mínimo sobre baseline para justificar cambio
COVERAGE_WEIGHT = 0.6  // peso del coverage (mustInclude satisfied)
QUALITY_WEIGHT = 0.4   // peso de la calidad (4 dimensiones)
```

**Funciones de puntuación (espejo de M26):**
- `composeOutputScore(signals)`: Compose score 0-10 de señales de grader.
- `deriveScenario(treatmentScore, baselineScore)`: Calcula absolute + delta.
- `aggregate(scenarios)`: Agrega resultados de múltiples escenarios.

**Protocolo Behavior Score (qa-guard):**
1. Al ejecutar evaluaciones conductuales: recoger señales del grader (mustInclude, quality dimensions).
2. Para cada scenario: aplicar `composeOutputScore()` → obtener score treatment + baseline.
3. Aplicar `deriveScenario()` → calcular absolute + delta para cada scenario.
4. Aplicar `aggregate()` → obtener score global del módulo.
5. Si `absoluteScore < ABS_MIN (8.5)` → fallar el módulo, requerir rollback o fix.
6. Si `lift < LIFT_MIN (1.0)` → advertencia: el cambio no justifica su costo.
7. Publicar scores en `qa.scoring_results.{module_id}` y en `shared_evidence`.
8. Consumir por mipa (M26 mirror) para alimentar el Feedback Loop (M21).

**Reglas de decisión (espejo de M26):**
| Condición | Acción RSC30 |
|-----------|-------------|
| `absoluteScore ≥ 8.5` y `lift ≥ 1.0` | Aprobado, continuar pipeline |
| `absoluteScore ≥ 8.5` pero `lift < 1.0` | Advertencia, documentar en changelog |
| `absoluteScore < 8.5` | Bloqueo — rollback o corrección requerida |
| `dropped > 0` | Advertencia — escenarios con señales corruptas |

**Integración con RSC23 (Pre-emptive QA):**
- Si `absoluteScore < ABS_MIN` → RSC23 marca el module como `degraded` y previene nuevas ejecuciones.
- Si `lift < LIFT_MIN` → RSC23 sugiere revertir al baseline para evitar regressión.

**Señales de calidad:**
| Señal | Umbral | Reacción |
|-------|--------|----------|
| `absoluteScore` | < 8.5 | Bloqueo — módulo degradado |
| `lift` | < 1.0 | Advertencia — cambio marginal |
| `dropped_scenarios` | > 0 | Advertencia — señales corruptas |
| `quality_dim_variance` | > 3 entre dimensiones | Eval inconsistente, revisar grader |

**No se ejecuta si:** no hay evaluaciones conductuales en la sesión (solo authoring, sin evals).

---

### RSC31 — Risk Assessment (Evaluación de Riesgo, espejo de M27)
Risk Assessment es el **espejo inverso de M27** en mipa: qa-guard implementa el sistema de
tiered review que determina qué nivel de revisión y aprobación necesita un cambio QA, basado en
**QUÉ toca** (no en quién lo hace).

**Tiers de riesgo (espejo de M27):**
| Tier | Descripción QA | Revisión requerida | Ejemplo |
|------|---------------|-------------------|---------|
| **R1 (LOW)** | Cambios triviales en QA | Auto-aprobado, 1 revisor | Docs, typs en prompts |
| **R2 (MEDIUM)** | Cambios con impacto moderado en QA | 2 revisores, test suite | Feature additions en evals |
| **R3 (HIGH)** | Cambios críticos en QA | 3 revisores + manager | Core logic en evals, security |
| **R4 (CRITICAL)** | Cambios irreversibles en QA | Approval committee + rollback plan | DB schema, deployment configs |

**Protocolo Risk Assessment (qa-guard):**
1. Identificar archivos modificados por el cambio QA.
2. Mapear cada archivo a un risk tier según el archivo system.
3. El tier máximo entre todos los archivos modificados determina el tier del change.
4. Aplicar política de revisión correspondiente antes de aprobar el PR.
5. Si hay conflicto entre files (ej: 1 R3 + 5 R1) → tomar el tier más alto.
6. Publicar resultado en `shared_evidence.risk.{module_id}` para mipa (M27 mirror).
7. Si no hay revisores disponibles para el tier → escalar + notificar.

**Integración con mipa (M27 mirror):**
- Cada módulo M1-M27 de mipa tiene un risk tier asociado.
- Antes de aprobar cambio QA que afecte a mipa: verificar tier requerido.
- Si mipa necesita R3+ y qa-guard solo aprobó R2 → **bloquear** cross-sync.
- Los resultados de risk assessment se comparten vía `shared_evidence.risk.{module_id}`.

**Señales de riesgo (espejo de M27):**
| Señal | Umbral | Reacción |
|-------|--------|----------|
| `unreviewed_r3` | > 0 en última semana | Alerta — proceso de revisión defectuoso |
| `tier_mismatch` | change_tier ≠ actual_review_depth | Bloqueo cross-sync |
| `escalation_needed` | no hay revisores disponibles | Escalar + notificar mipa |
| `risk_creep` | tendencia a R3+ creciente | Revisar thresholds del sistema |

**Integración con RSC23 (Pre-emptive QA):**
- Si riesgo detectado es R3+: RSC23 previene ejecución del cambio hasta completar revisiones.
- Si riesgo es R4+: requiere approval committee + rollback plan antes de cualquier acción.

**No se ejecuta si:** no hay cambios QA detectados (entorno limpio o solo lectura).

