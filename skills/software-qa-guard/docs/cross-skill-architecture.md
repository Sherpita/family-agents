# Arquitectura Cross-Skill: mipa ↔ software-qa-guard

> **Estado:** V1.0.0 | **Generado:** Fase 7 | **Fuentes:** SKILL.md mipa + SKILL.md software-qa-guard

---

## 1. Visión General

Este documento describe la **arquitectura de interoperabilidad** entre dos skills:

- **@mipa** — orquestación cognitiva, meta-prompting, arquitectura de agentes
- **@software-qa-guard** — auditoría transversal QA, validación de calidad, estandarización

Ambas comparten un **state cache** (`cross_state.json`) que actúa como interfaz de comunicación bidireccional.

```
┌─────────────────────────────────────────────────────────────────────┐
│                        CROSS-SYNC LAYER                            │
│                     cross_state.json (JSON)                        │
│                                                                     │
│  mipa (M22) ◄──────► Estado compartido ◀───────► RSC24       │
│     │                                                          │     │
│     │  Propietario: mipa.*                                    │  │
│     │  Lector: qa.*                                          │  │
│     │                                                          │  │
│     │  Espejo inverso de RSC24 (M22 ↔ RSC24)              │  │
│     │                                                          │  │
│  mipa (M23) ◄──────► Version Lock ◀───────► RSC25        │
│     │                                                          │     │
│     │  Propietario: mipa.version                              │  │
│     │  Lector: qa.version                                    │  │
│     │  Espejo invertido: qa-guard → mipa mínimo      │  │
│     │                                                          │  │
│  mipa (M24) ◄──────► Context Cache ◀───────► RSC27       │
│     │                                                          │     │
│     │  Propietario: mipa.context.*                            │  │
│     │  Lector: qa.context.*                                  │  │
│     │  Espejo directo: mismo ownership                   │  │
│     │                                                          │  │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 2. M22 (mipa) ↔ RSC24 (qa-guard): Cross-Sync

### Propósito
Sincronizar el estado de ambos agentes para evitar divergencia entre lo que mipa **piensa** y lo que qa-guard **verifica**.

### Flujo de datos
```
mipa genera plan → RSC24 verifica → hallazgos → plan actualizado
    │                                                    │
    │          cross_state.json                         │
    │  { mipa.*, qa.*, shared.* }                      │
    └──────────────────────────────────────────────────┘
```

### Reglas de propiedad (tablas)

| Zona | Propietario | Lector |
|------|------------|--------|
| `mipa.*` | M22 (mipa) | RSC24 |
| `qa.*` | RSC24 | M22 |
| `shared.*` | Ambos (escritura simultánea con lock) | Ambos |

### Señales de alerta

| Señal | Causa | Acción |
|-------|-------|--------|
| `mipa_version_newer` | mipa actualizado, qa-guard no | Actualizar qa-guard |
| `qa_version_newer` | qa-guard actualizado, mipa no | Actualizar mipa |
| `sync_gap` | Sin sync en >24h | Forzar sync |
| `state_corruption` | Datos inconsistentes | Rollback a último sync válido |

---

## 3. M23 (mipa) ↔ RSC25 (qa-guard): Version Locking

### Propósito
Evitar que mipa y qa-guard operen con versiones incompatibles.

### Matriz de compatibilidad (invertida)

| Versión mipa (mínimo) | Versión qa-guard (mínimo) |
|---------------------------|--------------------------|
| mipa ≥ 2.0.0 | qa-guard ≥ 3.0.0 |
| mipa ≥ 2.1.0 | qa-guard ≥ 3.1.0 |
| mipa ≥ 2.2.0 | qa-guard ≥ 3.2.0 |

### Protocolo
```
1. Leer cross_state.json (M22 o RSC24)
2. Extraer mipa.version y qa.version
3. Comparar con matriz de compatibilidad
4. Si incompatibles: bloquear ejecución, notificar
5. Si compatibles: permitir ejecución
```

### Señales de alerta

| Señal | Causa | Acción |
|-------|-------|--------|
| `mipa_version_below_minimum` | mipa < piso de qa-guard | Bloquear qa-guard |
| `qa_version_below_minimum` | qa-guard < piso de mipa | Bloquear mipa |
| `version_drift` | Diferencia >1 versión menor | Notificar actualización |
| `missing_version_info` | Sin version en cross_state | Registrar y forzar update |

---

## 4. M24 (mipa) ↔ RSC27 (qa-guard): Shared Context Cache

### Propósito
Compartir contexto entre ambos agentes para reducir tokens repetidos en sesiones consecutivas.

### Modelo de ownership

| Zona | Propietario | Lector |
|------|------------|--------|
| `mipa.context.*` | M24 (mipa) | RSC27 |
| `qa.context.*` | RSC27 (qa-guard) | M24 |
| `shared.context.*` | Ambos (escritura simultánea con lock) | Ambos |

### Protocolo
```
1. M24 escribe contexto mipa en mipa.context.*
2. RSC27 lee mipa.context.* para contexto adicional
3. RSC27 escribe contexto qa en qa.context.*
4. M24 lee qa.context.* para contexto adicional
```

### Señales de alerta

| Señal | Causa | Acción |
|-------|-------|--------|
| `cache_eviction` | Cache lleno | Evictear entradas antiguas |
| `context_mismatch` | Contexto divergente | Forzar refresh del contexto |
| `shared_lock_contention` | Contención de lock | Esperar o fallback a lectura |
| `cache_invalidation` | Invalidación forzada | Reconstruir desde estado |

---

## 5. Diagrama de Flujo Completo

```
┌─────────────────────────────────────────────────────────────────┐
│                        SESIÓN DE TRABAJO                        │
│                                                                 │
│  1. mipa (M1-M20)                                          │
│     ├── Genera plan, prompts, arquitectura                     │
│     ├── M22: Cross-Sync → Escribe mipa.* en cross_state.json   │
│     ├── M23: Version Lock → Verifica compatibilidad           │
│     ├── M24: Shared Context Cache → Escribe mipa.context.*    │
│     └── Entrega a qa-guard para auditoría                      │
│                                                                 │
│  2. software-qa-guard (RSC1-RSC25)                              │
│     ├── RSC23: Pre-emptive QA → Verifica plan antes ejecución  │
│     ├── RSC24: Cross-Sync → Verifica mipa.* vs qa.*           │
│     ├── RSC25: Version Lock → Verifica compatibilidad         │
│     ├── RSC27: Shared Context Cache → Escribe qa.context.*    │
│     ├── RSC9-RSC22: Auditorías transversales                   │
│     └── Reporta resultados a mipa                        │
│                                                                 │
│  3. Loop de retroalimentación                                   │
│     ├── mipa recibe hallazgos QA → ajusta plan/prompt     │
│     ├── mipa re-ejecuta con mejoras                       │
│     └── qa-guard verifica cambios → cierra ciclo              │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 6. Integración con Otros Módulos

| Módulo | Propósito | Dependencia |
|--------|-----------|-------------|
| RSC23 Pre-emptive QA | Verifica plan antes ejecutar | Usa cross_state.json (M22) |
| RSC10 Audit Ledger | Registro de auditorías | Se integra con cross_state.json |
| RSC17 Status Drift | Detecta discrepancias | Usa mipa.* de cross_state.json |
| RSC19 Repair/Recovery | Repara problemas | Usa cross_state.json para restaurar |
| RSC20 Divergence Detection | Mide desviación | Compara mipa.* vs real |

---

## 7. Contrato de Interoperabilidad

```json
{
  "cross_state_schema": {
    "version": "1.0.0",
    "lock": {
      "enabled": true,
      "timeout_ms": 5000,
      "max_retries": 3
    },
    "sync_interval": "24h",
    "zones": {
      "mipa": {
        "owner": "mipa (M22)",
        "reader": "software-qa-guard (RSC24)",
        "fields": ["plan", "prompts", "architecture", "status", "version"]
      },
      "qa": {
        "owner": "software-qa-guard (RSC24)",
        "reader": "mipa (M22)",
        "fields": ["findings", "audits", "quality_score", "version", "status"]
      },
      "shared": {
        "owner": "both (with lock)",
        "fields": ["last_sync", "sync_count", "version_mipa", "version_qa", "evidence"]
      }
    }
  }
}
```

---

## 8. Evolución

| Versión | Cambio | Módulo |
|---------|--------|--------|
| V1.0.0 | Estado compartido inicial | M22 + RSC24 |
| V1.1.0 | Version Locking | M23 + RSC25 |
| V1.2.0 | Context Cache compartido | M24 + RSC27 |
| V1.3.0 | Pre-emptive QA | RSC23 |

**Próximo objetivo:** M25 (mipa) + RSC28 (qa-guard): Feedback Loop Automation — retroalimentación automática de hallazgos QA al plan.
