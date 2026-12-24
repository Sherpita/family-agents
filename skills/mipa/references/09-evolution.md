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
