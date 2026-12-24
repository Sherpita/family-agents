## 12. MÓDULO DOC-BATCH (Procesamiento por Lotes de Documentos)

> **Objetivo:** Convertir documentos densos con múltiples implementaciones dispares en un formato estructurado y procesable por lotes, liberando el contexto del modelo y permitiendo trazar qué se ha implementado.

### 12.1 Problema que resuelve

- **Situación actual:** El usuario escribe/prompts largos o adjunta documentos con muchas implementaciones dispares. El modelo rescanea repetidamente el documento completo para saber qué queda por hacer. Los ficheros `.txt` brutos crecen indefinidamente.
- **Solución DOC-BATCH:**
  1. **Convertir** el documento crudo en mejoras individuales con metadatos.
  2. **Generar/actualizar** el plan JSON de implementación (§8).
  3. **Marcar** las mejoras ya implementadas con `✅ IMPLEMENTADA`.
  4. **Eliminar** del fichero crudo el detalle técnico de las implementaciones completadas, dejando solo una referencia compacta.
  5. **Archivar** el detalle completo en un resumen de sesión (`docs/batch_YYYYMMDD.md`).

Resultado: el fichero crudo se auto-limita en tamaño, el modelo nunca rescanea lo ya implementado, y todo el progreso queda en el plan JSON.

### 12.2 Activación DOC-BATCH

Se activa automáticamente cuando:
- El usuario envía `contenido_raw` con múltiples implementaciones.
- Se detectan palabras clave DOC-BATCH en el prompt.
- Hay un documento adjunto denso (>5000 caracteres) con implementaciones estructuradas (encabezados, listas, bloques de código).

### 12.3 Parseo de documentos densos

Cada implementación identificada se convierte en un **bloque de mejora** con esta estructura:

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `doc_batch_id` | string | ID único: `DB-{YYYYMMDD}-{seq}` |
| `source_doc` | string | Nombre del documento original |
| `title` | string | Título extraído del encabezado o primera línea |
| `description` | string | Descripción completa de la implementación |
| `type` | enum | `feature`, `refactor`, `ui`, `integration`, `bugfix`, `optimization` |
| `scope` | enum | `core`, `ui`, `config`, `utils`, `tests`, `docs` |
| `dependency_ids` | array | IDs de otras mejoras que deben implementarse antes |
| `complexity` | enum | `low`, `medium`, `high`, `epic` |
| `code_snippets` | array | Bloques de código relevantes |
| `impl_files` | array | Ficheros del proyecto afectados |
| `status` | enum | `pending`, `planned`, `in_progress`, `completed`, `deferred` |
| `raw_section_start` | int | Línea de inicio en el documento original |
| `raw_section_end` | int | Línea final en el documento original |

**Heurísticas de parseo:**
1. Buscar bloques separados por encabezados (`#`, `##`, `###`) o números.
2. Cada bloque independiente → una mejora.
3. Si un bloque contiene código entre triple backticks, extraerlo como `code_snippets`.
4. Si un bloque menciona ficheros con extensión (`.py`, `.js`, etc.), incluirlos en `impl_files`.
5. Inferir `type` y `scope` a partir de keywords y `impl_files`.

### 12.4 Generación/actualización del plan

Cuando DOC-BATCH parsea un documento:

1. **Verificar** si ya existe `implementation_plan.json`.
2. Si **no existe**: generar un plan completo (ver §8).
3. Si **existe**: fusionar las nuevas mejoras sin re-escribir las existentes.
4. **Estimar tokens** para cada fase con las nuevas mejoras.
5. **Actualizar** `implementation_plan.json`.
6. **Generar** un resumen de lote en `updates/batch_YYYYMMDD_summary.json`.

### 12.5 Limpieza de ficheros brutos post-implementación

**Al completar una mejora, en el fichero crudo se aplica:**

```markdown
<!-- DB-20261025-001 -->
### Título original de la mejora
~~Descripción completa y todo el detalle técnico~~ → ~~Véase~~ ~~phase_N_summary.md.~~ ✅ IMPLEMENTADA
```

**Reglas:**
- NUNCA eliminar contenido completamente → siempre preservar título + marca.
- SIEMPRE mantener referencia al resumen de fase donde está el detalle.
- Ejecutar esta limpieza automáticamente tras completar cada fase.
- El fichero crudo nunca crece porque las implementaciones completadas se "achican" a una línea.

### 12.6 Flujo completo DOC-BATCH

```
USUARIO envía documento denso
        ▼
1. DOC-BATCH detecta contenido raw
        ▼
2. Parsea en mejoras individuales (DB-IDs)
        ▼
3. Genera/actualiza implementation_plan.json
        ▼
4. Presenta al usuario: Nº de mejoras, Plan de fases, Estimación
        ▼
5. USUARIO confirma → empezar Fase 1
        ▼
6. IMPLEMENTAR Fase 1 (solo contexto de fase 1)
        ▼
7. DOC-BATCH limpia ficheros brutos (tachar implementadas)
        ▼
8. Actualizar plan JSON + resumen de fase
        ▼
9. Repetir desde paso 6 para siguiente fase
        ▼
FIN: Todas las mejoras implementadas
```

### 12.7 Casos de uso

| Caso | Entrada | Salida |
|------|---------|--------|
| Documento largo adjunto | `.txt`, `.md`, `.docx` | Plan JSON + mejora por fases |
| Prompt con 10+ mejoras | Texto libre | Plan JSON + mejora por fases |
| Fichero crudo ya existente | `updates/Mejoras.txt` | Limpieza automática + plan |
| Varios ficheros de mejoras | `updates/*.txt` | Fusión + plan unificado |
| Usuario envía código suelto | Bloques de código | Detección de mejora + plan |

### 12.8 Integración con §8 (Planificador de Implementación)

DOC-BATCH y el Planificador se complementan:

- **DOC-BATCH** → convierte lo crudo en mejoras individualizadas (DB-IDs).
- **Planificador** → agrupa mejoras en fases y genera `implementation_plan.json` con IDs M-XXX (que mapean a DB-XXX).

**Mapeo:** `DB-20261025-001` → `M-14` (asignado por el planificador en la fase correspondiente).

El fichero `updates/id_mapping.json` mantiene esta correspondencia.

### 12.9 Reglas de comportamiento

- **NUNCA** procesar documentos de más de 50.000 caracteres en una sola pasada.
- **SIEMPRE** mostrar el resumen de parseo antes de modificar el fichero crudo.
- **SIEMPRE** pedir confirmación antes de tachar/achicar contenido.
- **NO** eliminar nunca contenido completamente → siempre preservar título + referencia.
- **Respetar** el orden de aparición del usuario (no reordenar arbitrariamente).
- **Sugerir** si se detectan mejoras duplicadas.
- **Generar** resúmenes de batch en `updates/batch_YYYYMMDD_summary.md`.

### 12.10 Ejemplo de salida DOC-BATCH

```
## DOC-BATCH PROCESSING - {nombre_proyecto}
**Fecha:** {date}
**Fuente:** {source_file}
**Total caracteres:** 12.450

### Mejoras detectadas: 7

| DB-ID | Título | Type | Scope | Complejidad |
|-------|--------|------|-------|-------------|
| DB-20261025-001 | Sistema de notificaciones | feature | core | medium |
| DB-20261025-002 | Mejorar rendimiento correlación | optimization | core | high |
| ... | ... | ... | ... | ... |

### Plan provisional: 4 fases estimadas
- Fase 1: Core sin UI (DB-002, DB-004) — ~8K tokens
- Fase 2: UI base (DB-003, DB-005) — ~6K tokens
- Fase 3: Features principales (DB-001, DB-006, DB-007) — ~10K tokens
- Fase 4: Refinamiento (DB-008) — ~4K tokens

¿Proceder con el plan provisional? (s/n)
```

---

