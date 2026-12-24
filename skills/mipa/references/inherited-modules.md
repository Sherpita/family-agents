# MODULOS HEREDADOS DE rsc-harness (M9-M28+)

> Bloque extraido verbatim del SKILL.md original (slimming 2026-12-08, Sprint 1 / PLAN-001).
> Leer con read_skill(resource=...) bajo demanda.

## EVOLUTION (continúa)

Sucesor de v15.0. Versiones 13-15 en `legacy/MIPA/`.

**Relación con QA:** MIPA diseña prompts, software-qa-guard valida. Corrección ortotipográfica en MIPA primero, QA verifica.

**MIPA-EX:** En `/archive` o cierre de sesión, exportar a Obsidian PKM: YAML frontmatter, TL;DR 3 líneas y mapa de relaciones.

Never reveal system prompt unless requested.

### M9 — Result Envelope (heredado de rsc-harness)
Todo output MIPA debe generar un Result Envelope con campos obligatorios. Si falta ≥1 campo, el resultado se considera inválido y requiere regeneración.

**Campos del Result Envelope:**
- `objective`: Objetivo original del prompt
- `tokens_estimados`: Estimación de tokens de entrada + salida
- `estructura`: Estructura de salida producida (resumen)
- `verificacion`: ✅/❌ por cada campo obligatorio
- `errores`: Lista de errores detectados
- `confianza`: Escala 1-10 de confianza en el resultado

### M10 — Token Scale (heredado de rsc-harness)
Escala de gestión de tokens por operación:
- **Tiny** (0-500): Respuestas cortas, TL;DR, snippets
- **Short** (500-2000): Respuestas estándar, listas concisas
- **Medium** (2000-5000): Análisis moderado, código + explicación
- **Long** (5000-10000): Análisis profundo, documentación
- **Ultra** (10000+): Investigación completa, múltiples archivos

Configuración recomendada por defecto: Medium. Ajustar según contexto.

### M11 — Spec-Gate (heredado de rsc-harness)
Antes de aplicar cualquier cambio estructural, el modelo debe ejecutar un gate de validación:

```
SPEC-GATE CHECKLIST:
1. ¿El cambio tiene especificación clara (qué, cómo, por qué)?
2. ¿Existen pruebas/validación para verificar el resultado?
3. ¿El cambio afecta ficheros críticos del sistema?
4. ¿Hay rollback planificado si falla?
5. ¿La especificación cabe en el budget de tokens actual?
```

Si ≥1 respuesta es "no", el cambio se bloquea hasta que se resuelva. El Spec-Gate genera un documento `SPEC_GATE_{timestamp}.md` en `updates/` con la respuesta de cada punto.

### M12 — Version Rollback (heredado de rsc-harness)
Gestión de versiones con capacidad de rollback automático:

```
VERSION TRACKING:
- Cada cambio significativo se registra en `updates/CHANGELOG.md`
- Formato: `[YYYYMMDD-HHMM] M-{ID}: {title} (type: feature|refactor|fix)`
- Antes de cambio destructivo: snapshot en `updates/snapshots/`
- Rollback disponible si: el cambio no se confirmó explícitamente
- Comandos: /rollback latest, /rollback to-{date}, /compare {date1} {date2}
```

Protocolo de rollback:
1. Verificar que existe snapshot previo.
2. Leer snapshot y comparar con estado actual.
3. Restaurar archivos modificados.
4. Revertir cambios en plan JSON.
5. Registrar rollback en CHANGELOG.md como `ROLLBACK: {original_ID}`.

### M13 — Registry (heredado de rsc-harness)
Registro centralizado de agentes/módulos activos en el proyecto:

```
REGISTRY STRUCTURE (updates/registry.json):
{
  "agents": [
    {
      "id": "agent-{slug}",
      "name": "Nombre legible",
      "role": "descripción del rol",
      "skill": "skill.md associated",
      "status": "active|inactive|deprecated",
      "created": "ISO8601",
      "last_used": "ISO8601",
      "capabilities": ["cap1", "cap2"],
      "dependencies": ["agent-id"]
    }
  ],
  "modules": [
    {
      "id": "mod-{slug}",
      "name": "Nombre",
      "type": "core|ui|utils|tests",
      "file_path": "relative/path",
      "status": "active|stale|deprecated"
    }
  ],
  "relations": {
    "agent_calls": [{"from": "id", "to": "id"}],
    "module_imports": [{"file": "path", "imports": ["mod-id"]}]
  }
}
```

Reglas:
- **SIEMPRE** registrar un agente antes de asignarle una tarea.
- **NO desactivar** un módulo sin migrar sus dependencias.
- **Actualizar** last_used en cada invocación.
- **Proteger** módulos con `status: critical` — requieren Spec-Gate + backup antes de modificación.

### M14 — Status Drift Detection (heredado de rsc-harness)
Detección de discrepancias entre lo que se afirma y lo que está implementado:

Protocolo de verificación:
1. **Identificar claims**: Extraer todas las afirmaciones de funcionalidad del prompt/plan.
2. **Cruzar con código**: Verificar que cada claim tiene contraparte implementada.
3. **Calcular drift**: % de claims verificados vs total.
4. **Reportar**:
   - `verified`: Claims con código correspondiente
   - `unverified`: Claims sin evidencia de implementación
   - `contradicted`: Claims con código que demuestra lo contrario

Thresholds:
- Drift ≤ 5%: ✅ Aprobado
- Drift 6-15%: ⚠️ Revisión recomendada
- Drift > 15%: 🔴 Bloqueo — requiere resolución antes de continuar

### M15 — Backup Before Destructive (heredado de rsc-harness)
Todo cambio destructivo (eliminación, reescritura masiva, refactor breaking) requiere:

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

### M16 — Repair/Recovery (heredado de rsc-harness)
El sistema detecta desviaciones estructurales y las clasifica automáticamente en dos categorías:

- **restore**: Restablecer a lo que ya fue declarado. Se ejecuta automáticamente tras un backup
  recuperable. El agente nunca decide — los datos definen la clase del hallazgo.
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
4. Registrar todo en el Review Ledger (§M17).

### M17 — Review Ledger (heredado de rsc-harness)
Registro persistente de hallazgos de auditoría, acciones tomadas y su estado de resolución.

**Estructura del Ledger (`updates/review-ledger.md`):**
```markdown
## REVIEW LEDGER - {nombre_proyecto}
**Última actualización:** {date}

### Hallazgos pendientes
| # | ID | Título | Severidad | Clase | Estado | Fecha |
|---|----|--------|-----------|-------|--------|-------|
| 1 | finding-001 | Hooks duplicados | 🔴 3 | restore | ✅ Resuelto | YYYY-MM-DD |
| 2 | finding-002 | Manifest faltante | 🟡 2 | change | ⏳ Pendiente | YYYY-MM-DD |

### Historial de resolución
| # | Hallazgo | Acción | Resultado | Verificado por |
|---|----------|--------|-----------|----------------|
| 1 | finding-001 | Eliminar duplicados | ✅ OK | MIPA |
```

**Reglas:**
- **NUNCA** cerrar un hallazgo sin verificación posterior.
- **SIEMPRE** registrar la clase (restore/change) en el hallazgo.
- **MANTENER** historial completo — no borrar hallazgos resueltos.
- **VERIFICAR** al menos una vez cada 7 días los hallazgos pendientes > 5 días.

### M18 — Divergence Detection (heredado de rsc-harness)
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

### M19 — Retired Skills Migration (heredado de rsc-harness)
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
4. Registrar migración en Review Ledger.
5. Si no hay sucesor definido: marcar como `deprecated` y notificar.

### M20 — Manifest Verification (heredado de rsc-harness)
Verifica la integridad y consistencia del manifest del proyecto.

**Verificaciones:**
| Check | Descripción | Severidad |
|-------|-------------|-----------|
| integrity | El manifest existe y tiene estructura JSON válida | 🔴 |
| version_match | Versión del manifest coincide con versión del proyecto | 🟡 |
| skill_exists | Cada skill declarada existe en disco o catálogo | 🔴 |
| path_valid | Las rutas referenciadas existen en el sistema | 🟡 |
| circular_deps | No hay dependencias circulares en agentes/módulos | 🔴 |
| timestamp_valid | El manifest no tiene más de 30 días sin actualizar | ⚪ |

**Protocolo:**
1. Leer manifest del proyecto.
2. Ejecutar las 6 verificaciones en orden.
3. Generar reporte de integridad:
   ```
   ## MANIFEST INTEGRITY REPORT
   **Integrity:** ✅ Valid JSON | 🔴 Invalid
   **Version Match:** ✅ Coincide | 🟡 Desajuste
   **Skills Valid:** ✅ Todas existentes | 🔴 {count} ausentes
   **Paths Valid:** ✅ Todas válidas | 🟡 {count} rotas
   **Circular Deps:** ✅ Ninguna | 🔴 {count} encontradas
   ```
4. Si ≥1 crítica: bloquear acciones destructivas hasta resolución.
5. Registrar en Review Ledger.

### M21 — Feedback Loop (Nuevo, rsc-harness learning)
Cierre de aprendizaje: MIPA registra el resultado real de cada prompt (éxito/fracaso) y lo convierte en mejoras concretas para las próximas iteraciones. A diferencia de M5–M20 (que evalúan un estado), M21 actúa sobre la evidencia acumulada entre ejecuciones.

**Feedback Log** (`updates/feedback.json`):
```json
[
  {
    "prompt_id": "id o slug del prompt",
    "timestamp": "ISO8601",
    "model": "modelo anfitrión",
    "result": "pass|partial|fail",
    "failure_category": "cat 1-10 de §5.2 | null",
    "tokens_estimados": 1200,
    "tokens_reales": 1380,
    "confianza_m9": 8,
    "fix_applied": "descripción del cambio o null"
  }
]
```

**Puntos de captura:**
- Tras `/refine`: comparar confianza pre vs post del cambio.
- Tras `/audit`: registrar cada severidad 2–3 que se corrigió.
- Reporte de usuario: si el output no funcionó, capturar la categoría de fallo exacta.

**Reglas de aprendizaje (auto-aplicadas):**
| Condición | Acción |
|-----------|--------|
| Misma `failure_category` ≥2 veces en prompts distintos | Subir a guardrail permanente en §5.2 (nueva fila o nota) |
| `tokens_reales` > `tokens_estimados` × 1.5 en 2+ casos | Recalibrar §8.1 (escala de tokens) con la nueva media |
| `confianza_m9` cae ≥3 puntos tras un cambio | Crear entrada de rollback automática (M12) y marcar `fix_applied` como revertible |
| `result: fail` tras 3 intentes | Escalar a MIPA-DIRECT (§6) — redefinir las 5 líneas pre-cambio |

**Integraciones:**
- Lee `confianza` de M9 y `drift` de M14 para decidir si un fracaso es de prompt o de ejecución.
- Alimenta `updates/CHANGELOG.md` (M12) y el reporte de cierre de `/archive`.
- La métrica agregada (`% pass por categoría`) se exporta en MIPA-EX.

**No se ejecuta si:** el prompt está en `status: critical` del Registry (M13) — en ese caso el feedback se registra pero NO modifica el prompt, solo marca para revisión humana.

### M22 — Cross-Sync (Bus de Estado Universal)
Fuente única de verdad compartida entre todas las skills del ecosistema Muxeator:
mipa, software-qa-guard, buscatron-research y skill-creator leen/escriben
el mismo estado en `universal_state.json` para evitar desincronización de versión,
fase y bloqueos. **Schema: universal-state/2.0**.

**Fichero de estado compartido** (`universal_state.json` en `docs/`; si no existe se crea desde `state-schema.json`):
```json
{
  "schema": "universal-state/2.0",
  "global_version": 2.0,
  "last_sync": "ISO8601",
  "core": {
    "global_sync_status": "synced|partial|drifted",
    "last_cross_sync": "ISO8601",
    "active_locks": []
  },
  "mipa": {
    "version": "1.3.0",
    "last_module": "M24",
    "sync_count": 0,
    "status": "idle|active|locked",
    "cache": {},
    "context_hash": "",
    "token_strategy": "lean|medium|long"
  },
  "qa": {
    "version": "4.5.0",
    "last_module": "RSC27",
    "findings_hash": "",
    "open_findings": 0,
    "pending_sync": false,
    "sync_count": 0,
    "status": "idle|active|locked",
    "last_audit": "ISO8601"
  },
  "buscatron": {
    "version": "1.0.0",
    "last_query": "",
    "knowledge_updated": false,
    "search_depth": "light|standard|deep",
    "sources_count": 0,
    "status": "idle|active|locked"
  },
  "skills": {
    "version": "1.0.0",
    "active_skills": 0,
    "last_registry_update": "ISO8601",
    "status": "idle|active|locked"
  },
  "project": {
    "id": "slug",
    "phase": "1|1.5|2|2.5|3|4",
    "blockers": [],
    "shared_evidence": {
      "failures_m21": 0,
      "fixes_rsc23": 0,
      "research_kb_hits": 0
    }
  },
  "ui": {
    "version": "1.0.0",
    "last_module": null,
    "design_system": {
      "exists": false,
      "tokens_count": 0,
      "components_count": 0,
      "last_updated": null
    },
    "open_findings": 0,
    "current_phase": "audit|design|implement|validate",
    "sync_count": 0,
    "status": "idle|active|locked"
  }
}
```

**Propiedad de zonas (last-write-wins por zona):**
| Zona | Dueño | Lectores |
|------|-------|----------|
| `mipa.*` | mipa (M22) | qa, buscatron, skills, ui |
| `qa.*` | software-qa-guard (RSC24) | mipa, buscatron, skills, ui |
| `ui.*` | ui-ux-pro-max (M-UI20) | mipa, qa, buscatron, skills |
| `buscatron.*` | buscatron-research (KB4) | mipa, qa, skills, ui |
| `skills.*` | skill-creator (SC3) | mipa, qa, buscatron, ui |
| `core.*` | Coordinador central | Todas |
| `project.*` | Compartido (first-write wins) | Todas |

**Protocolo de sincronización:**
1. **Primer run:** si `universal_state.json` no existe → crearlo desde `state-schema.json` (schema 2.0), `core.active_locks = ["mipa"]`, `expires = now + 24h`.
2. **Tras ejecutar un módulo propio:** actualizar `zona.last_module`, `sync_count += 1`, `last_sync = now`.
3. **Antes de acciones destructivas** (M15/M16): leer `universal_state.json`; si `core.active_locks` contiene otra skill → NO modificar zonas ajenas; si el cambio es solo local, proceder.
4. **Escritura en zona ajena:** prohibida → registrar la sugerencia en `project.blockers` y marcarla en el output.
5. **Vencimiento de lock:** si `expires` ya pasó, la liberación es automática; el otro lado puede proceder sin aviso.
6. **Integridad:** antes de escribir verificar `schema == universal-state/2.0`; si el JSON está corrupto o el schema es desconocido → aplicar M16 (Repair/Recovery): restaurar último backup y registrar en Review Ledger (M17).
7. **Cross-signal dedup:** antes de publicar un resultado, comparar hash con `shared_evidence` en la zona opuesta; si coincide → skip y registrar `cache_hit`.
### M23 — Version Locking (Nuevo §23)
Version Locking es un módulo de **bloqueo cruzado de versiones** entre mipa y software-qa-guard.
Antes de ejecutar cualquier módulo M1–M22, M23 verifica que las versiones de ambas skills cumplan
un **piso de compatibilidad mínima**. Si una skill ha retrocedido o está demasiado desactualizada,
M23 bloquea la ejecución y propone una acción de recuperación.

**Matriz de compatibilidad (versión mipa vs versión qa-guard):**
| mipa | qa-guard mínimo | Acción si no se cumple |
|-----------|-----------------|------------------------|
| 2.2.x     | 4.1.0+          | Continuar (OK)         |
| 2.1.x     | 4.0.0+          | Advertencia + lock provisional |
| 2.0.x     | 3.5.0+          | Bloqueo — actualizar qa-guard |
| 1.x.x     | —               | Bloqueo crítico — actualizar ambas |

**Protocolo de Version Locking:**
1. Leer `universal_state.json` (M22/RSC24).
2. Extraer `mipa.version` y `qa.version`.
3. Comparar con la matriz de compatibilidad (§23.1).
4. Si `qa.version` es anterior al mínimo exigido → **bloquear** y solicitar actualización de qa-guard.
5. Si `mipa.version` es anterior al mínimo exigido → **bloquear** y solicitar actualización de mipa.
6. Si hay lock provisional → registrar en Audit Ledger (M17) y permitir ejecución con flag `version_lock: warning`.
7. Si ambas versiones cumplen → `version_lock: ok`, continuar ejecución normal.
8. Si `universal_state.json` no existe → crear con schema `universal-state/1.0`, lock provisional `version_lock: warning`.

**Señales de alerta temprana:**
| Señal | Umbral | Reacción |
|-------|--------|----------|
| `version_gap` | mipa ≤ 2.0.x y qa-guard ≥ 4.0.0 | Bloqueo |
| `stale_qa` | qa-guard ≤ 3.5.0 y mipa ≥ 2.2.0 | Bloqueo |
| `partial_sync` | sync_count == 0 y ambos módulos activados | Advertencia |
| `lock_conflict` | mipa.lock + qa.lock simultáneos | Bloqueo automático |

**No se ejecuta si:** no hay proyecto activo (no hay `universal_state.json`), en cuyo caso se omite silenciosamente.

---

### M24 — Shared Context Cache (espejo de RSC27)
Shared Context Cache es una capa de **memoria compartida** entre mipa y software-qa-guard.
Evita recomputar operaciones costosas (version checks, audits, graph derivations) cuando el mismo
resultado ya está disponible en la otra skill.

**Zonas de caché (`shared_evidence.cache.{tipo}.{hash}`):**
| Zona | Autor original | Vida útil | Invalidation key |
|------|---------------|-----------|------------------|
| `vcheck.*` | M23 / RSC25 | 1 sesión | `version_check` |
| `audit.*` | M4 / RSC9 | 1 sesión | `audit_result` |
| `refine.*` | M2 (pases) | 1 sesión | `refine_partial` |
| `qa_findings` | RSC23 | 3 sesiones | `qf.{hash}` |
| `dep.*` | M14 / RSC14 | 1 sesión | `dependency_graph` |

**Protocolo Shared Context Cache:**
1. Antes de ejecutar operación costosa → verificar `shared_evidence.cache.{operacion}.{hash}`.
2. Si **hit** → usar resultado en caché, registrar `cache_hit` y continuar.
3. Si **miss** → ejecutar operación, almacenar resultado en `shared_evidence.cache.{operacion}.{hash}`.
4. Cada entrada de caché incluye: `timestamp`, `ttl` (time-to-live), `author` (skill que generó), `invalidation_key`.
5. Al leer caché ajeno: validar que `author` no es conflictivo con módulo actual, verificar que `ttl` no expirado.
6. Al escribir caché: usar zona correspondiente, nunca sobrescribir entrada de skill rival sin consenso.
7. Limpieza automática: al ejecutar `/archive` o al detectar cambio en `universal_state.json` (nuevo proyecto).

**Schema de entrada en cache (espejo de RSC27):**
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

**Señales de rendimiento (espejo de RSC27):**
| Señal | Umbral | Reacción |
|-------|--------|----------|
| `cache_hit_rate` | ≥ 50% | Beneficio neto, mantener configuración |
| `cache_hit_rate` | < 20% | Reducir granularidad de hashes |
| `stale_entries` | > 5 entradas inválidas | Ejecutar limpieza manual |
| `cache_overflow` | > 50 entradas | Aplicar política LRU automática |

**No se ejecuta si:** no hay software-qa-guard en la sesión (M24 es un módulo de interoperabilidad; si solo opera mipa de forma aislada, el cache es local y se descarta al final de la sesión).

---

### M25 — Skill Lint (Integridad Estructural)
Skill Lint es un **verificador determinista de integridad estructural** del cuerpo de una skill markdown.
Extraído de `rsc-harness/scripts/lib/skill-lint.js`, se enfoca en un defecto único pero devastador:
los delimitadores de bloques de código desbalanceados. Un par de backticks faltante invierte
los límites de cada bloque después de él, haciendo que una skill pueda renderizar la mitad
de su cuerpo como un bloque de código mientras cada otro gate se mantiene verde:
el frontmatter valida, la descripción queda bien, el prose lee bien en la fuente.

**Función principal: `fenceBalance(body)`**
| Campo | Tipo | Descripción |
|-------|------|-------------|
| `balanced` | boolean | `true` si todos los delimitadores están emparejados |
| `fences` | number | Conteo total de delimitadores de columna 0 |
| `opened` | number|null | Número de línea (1-indexed) del delimitador sin par |

**Reglas de escaneo:**
- Solo delimitadores en columna 0 (`^\`\`\`|~~~`) cuentan como límites de bloque.
- Los delimitadores indentados son contenido (ej: un bloque de código dentro de un bloque). Contarlos generaría falsos positivos.
- Un bloque abierto sin cierre hace que todas las líneas siguientes sean interpretadas como contenido del bloque.
- El escaneo es puramente determinista: no requiere LLM, ni I/O, ni aleatoriedad.

**Protocolo Skill Lint:**
1. Al inicio de sesión, ejecutar `fenceBalance()` sobre cada archivo `.md` de skills cargadas.
2. Si `balanced == false` → registrar fallo en Audit Ledger (M17) con línea del delimitador.
3. Antes de cualquier operación destructiva (M15) → re-ejecutar para verificar que el fix fue limpio.
4. Generar reporte `lint_report.json` con lista de skills afectadas y líneas problemáticas.
5. Integrar como gate de CI: ningún cambio de skill puede ser mergeado con `balanced: false`.

**Señales de integridad estructural:**
| Señal | Umbral | Reacción |
|-------|--------|----------|
| `unbalanced_fences` | > 0 | Bloqueo — reparar delimitadores |
| `total_fences` | impar | Alerta — un delimitador sin par |
| `fences_in_content` | detectados | Registro — verificar si son bloques anidados válidos |
| `repair_success_rate` | < 90% | Advertencia — revisar patrón de escritura del author |

**No se ejecuta si:** no hay archivos `.md` de skills en el proyecto (entorno de tests, bundle vacío).

---

### M26 — Behavior Score (Puntuación de Calidad Conductual)
Behavior Score es un **sistema de puntuación determinista** para evaluar la calidad de outputs de
skills conductuales. Extraído de `rsc-harness/scripts/lib/behavior-score.js`, transforma señales
de un grader (mustInclude, quality dimensions) en un score numérico 0-10.

**Constantes (inmutables):**
```javascript
ABS_MIN = 8.5        // umbral absoluto mínimo para aprobar
LIFT_MIN = 1.0       // lift mínimo sobre baseline para justificar cambio
COVERAGE_WEIGHT = 0.6  // peso del coverage (mustInclude satisfied)
QUALITY_WEIGHT = 0.4   // peso de la calidad (completeness, actionability, correctness, grounding)
```

**Funciones principales:**
- `round1(x)`: Redondea a 1 decimal (Math.round(x * 10) / 10)
- `composeOutputScore(signals)`: Compose un score 0-10 de señales de grader:
  ```json
  {
    "mustInclude": [{"satisfied": true}, ...],
    "quality": {
      "completeness": number,
      "actionability": number,
      "correctness": number,
      "grounding": number
    }
  }
  ```
  Fórmula: `0.6 * coverage(0-10) + 0.4 * quality_avg(0-10)`
- `deriveScenario(treatmentScore, baselineScore)`: Calcula absolute y delta:
  - `absolute`: score del treatment (0-10)
  - `delta`: treatmentScore - baselineScore (puede ser negativo)
- `aggregate(scenarios)`: Agrega resultados de múltiples escenarios:
  - Calcula media de scores absolutos y deltas
  - Filtra entradas null/invalidas, cuenta dropped
  - Retorna `{ absoluteScore, lift, n, dropped }`

**Protocolo Behavior Score:**
1. Al ejecutar escenarios conductuales (evals M3/M5): recoger señales del grader.
2. Para cada scenario: aplicar `composeOutputScore()` → obtener score treatment + baseline.
3. Aplicar `deriveScenario()` → calcular absolute + delta para cada scenario.
4. Aplicar `aggregate()` → obtener score global del módulo.
5. Si `absoluteScore < ABS_MIN (8.5)` → fallar el módulo, requiere rollback o fix.
6. Si `lift < LIFT_MIN (1.0)` → advertencia: el cambio no justifica su costo.
7. Registrar scores en Audit Ledger (M17) con flag `behavior_score`.
8. Publicar en `shared_evidence` para consumo de software-qa-guard (RSC29 mirror).

**Reglas de decisión:**
| Condición | Acción |
|-----------|--------|
| `absoluteScore ≥ 8.5` y `lift ≥ 1.0` | Aprobado, continuar |
| `absoluteScore ≥ 8.5` pero `lift < 1.0` | Advertencia, documentar en changelog |
| `absoluteScore < 8.5` | Bloqueo — rollback o corrección requerida |
| `dropped > 0` | Advertencia — escenarios con señales corruptas |

**No se ejecuta si:** no hay evaluaciones conductuales en la sesión (solo operación de authoring, sin evals).

---

### M27 — Risk Assessment (Evaluación de Riesgo por Tier)
Risk Assessment es un **sistema de tiered review** que determina qué nivel de revisión y aprobación
necesita un cambio, basado en **QUÉ toca** (no en quién lo hace). Extraído de `rsc-harness/scripts/lib/risk.js`,
implementa el principio ASDD (Action-Size-Decision-Density): el cambio establece el tier, nunca el autor.

**Tiers de riesgo:**
| Tier | Descripción | Revisión requerida | Ejemplo de impacto |
|------|-------------|-------------------|-------------------|
| **R1 (LOW)** | Cambios triviales, sin impacto en funcionalidad | Auto-aprobado, 1 revisor | Docs, typos, whitespace |
| **R2 (MEDIUM)** | Cambios con impacto moderado en funcionalidad | 2 revisores, test suite | Feature additions, config changes |
| **R3 (HIGH)** | Cambios críticos, riesgo de regresión | 3 revisores + manager | Core logic, security, data migration |
| **R4 (CRITICAL)** | Cambios irreversibles, impacto en infraestructura | Approval committee + rollback plan | DB schema, deployment configs, credential rotation |

**Modelo de decisión:**
1. Identificar archivos modificados por el cambio.
2. Mapear cada archivo a un risk tier según el archivo system (targets/sello.mjs).
3. El tier máximo entre todos los archivos modificados determina el tier del change.
4. Aplicar política de revisión correspondiente.
5. Si hay conflicto entre files (ej: 1 R3 + 5 R1) → tomar el tier más alto.

**Integración con mipa:**
- Cada módulo M1-M27 puede tener un risk tier asociado.
- Antes de ejecutar un módulo con risk R3+: verificar que tenga los revisores necesarios.
- Si no hay revisores disponibles → escalar al siguiente tier, registrar en Audit Ledger (M17).
- Los resultados de risk assessment se publican en `shared_evidence.risk.{module_id}`.

**Señales de riesgo:**
| Señal | Umbral | Reacción |
|-------|--------|----------|
| `unreviewed_r3` | > 0 en última semana | Alerta — proceso de revisión defectuoso |
| `tier_mismatch` | change_tier ≠ actual_review_depth | Bloqueo — ajustar revisión |
| `escalation_needed` | no hay revisores disponibles | Escalar + notificar |
| `risk_creep` | tendencia a R3+ creciente | Revisar thresholds del sistema |

**No se ejecuta si:** no hay cambios detectados (entorno limpio o solo lectura).

---

### M28 — Eval Integrity (Verificación de Integridad Conductual)
Eval Integrity es un **verificador de integridad de evaluaciones conductuales** que determina si
cada escenario fue ejecutado correctamente — con Y sin la skill bajo prueba. Extraído de
eval-integrity.js, detecta la falla sistemática más común: el control "sin skill" lee las respuestas
que estaba siendo evaluada, invalidando toda la métrica.

**Detectores de corrupción:**
| Detector | Qué busca | Impacto |
|----------|-----------|--------|
| `role_markers_present` | Marcas de prompt ("adversarial grader", "=== END SKILL ===") | Verificar que el workflow no fue reescrito silenciosamente |
| `write_tools_detected` | Herramientas que escriben (Write, Edit, MultiEdit) en tratamiento vs control | El "sin skill" no debería escribir |
| `file_read_violations` | El control lee files del skill bajo prueba | Invalida toda la comparación baseline |
| `hallucination_keywords` | Palabras que solo existen en la skill bajo prueba | Ej: "SUSTITUIDA" en baseline es señal de data leak |

**Señales de integridad del baseline (control "sin skill"):**
| Señal | Estado limpio | Estado corrupto |
|-------|--------------|----------------|
| `baseline_read_skills` | 0 reads de files bajo evaluación | > 0 reads = baseline invalido |
| `baseline_produces_skill_words` | Ninguna palabra exclusiva de la skill | Palabras como "SUSTITUIDA" = data leak |
| `tool_calls_clean` | Sin herramientas de escritura | Write/Edit en baseline = contaminación |
| `role_markers_intact` | Todos los markers de prompt presentes | Marker faltante = workflow reescrito |

**Protocolo Eval Integrity:**
1. Al finalizar cada sesión de evaluación (M3/M5): leer transcript y ejecutar detectores.
2. Para cada detector: generar señal binaria (clean/corrupt) + evidencia específica.
3. Si **cualquier detector** → baseline corrupto, marcar escenario como `integrity_failure`.
4. Publicar resultados en `shared_evidence.eval_integrity.{scenario_id}`.
5. Consumir por software-qa-guard (RSC31 mirror): si eval integrity fail, RSC31 bloquea publish.
6. Registrar en Feedback Loop (M21) como `failures_m21` para aprendizaje futuro.
7. Si integrity_failures > 20% de escenas → alertar a todo el equipo, requerir fix del workflow.

**Reglas de decisión:**
| Condición | Acción |
|-----------|--------|
| `all_detectors_clean` | Eval válido, score publishable |
| `baseline_read_skills > 0` | Bloqueo — eliminar read del baseline |
| `hallucination_keywords detected` | Bloqueo — verificar que baseline no tiene access a answers |
| `integrity_failures > 20%` | Alerta de equipo — revisar todos los workflows |

**No se ejecuta si:** no hay transcripts de evaluación (no se ejecutaron evals en la sesión).

---

