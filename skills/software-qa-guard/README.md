# software-qa-guard

> **QA Transversal · Estandarización · Plan de Implementación · DOC-BATCH · Auditoría UI/UX**  
> **Versión:** 4.2.0 | **Última actualización:** 2026-11-21

---

## 1. ¿Qué es?

`software-qa-guard` es un módulo de validación de calidad transversal para proyectos de software. Opera como un **auditor independiente** que verifica, estandariza y repara código y procesos sin necesidad de acceso directo al repositorio.

### Roles principales:

| Rol | Descripción |
|-----|-------------|
| **QA Transversal** | Análisis profundo de código con 16 módulos independientes |
| **Estandarización** | Normalización de estructura, formato y convenciones |
| **Plan de Implementación** | Planificación estructurada con tracking JSON |
| **DOC-BATCH** | Procesamiento por lotes de documentos densos |
| **Auditoría UI/UX** | Análisis visual de interfaces |

## 2. Arquitectura

```
┌─────────────────────────────────────────────────────┐
│                   software-qa-guard                  │
│                                                     │
│  ┌───────────┐ ┌───────────┐ ┌──────────────────┐  │
│  │ QA        │ │ Standard. │ │ Implementation   │  │
│  │ Modules   │ │ ization   │ │ Plan             │  │
│  │ (RSC9-RSC22)│ │ (§7)     │ │ (§8)            │  │
│  └───────────┘ └───────────┘ └──────────────────┘  │
│                                                     │
│  ┌───────────────────┐  ┌──────────────────────┐   │
│  │ DOC-BATCH         │  │ Pre-emptive QA       │   │
│  │ (§12)             │  │ (RSC23)              │   │
│  └───────────────────┘  └──────────────────────┘   │
│                                                     │
│  ┌───────────────────┐  ┌──────────────────────┐   │
│  │ Cross-Sync        │  │ Version Locking      │   │
│  │ (RSC24)           │  │ (RSC25)              │   │
│  └───────────────────┘  └──────────────────────┘   │
│                                                     │
│  ┌───────────────────┐  ┌──────────────────────┐   │
│  │ Shared Context    │  │ Visual Audit         │   │
│  │ Cache (RSC27)     │  │ (§11)                │   │
│  └───────────────────┘  └──────────────────────┘   │
└─────────────────────────────────────────────────────┘
         │                              │
         │ cross_state.json             │
         ▼                              ▼
┌──────────────────┐           ┌──────────────────┐
│   mipa      │◄─────────►│  Cross-State     │
│   (M22/M23/M24)  │  Sync     │  (shared state)  │
└──────────────────┘           └──────────────────┘
```

## 3. Módulos

### RSC1–RSC8: Patrones base

| Módulo | Nombre | Descripción |
|--------|--------|-------------|
| RSC1 | Result Envelope | Salida auto-validada |
| RSC2 | Token Scale | Gestión de recursos computacionales |
| RSC3 | Dynamic Context Window | Contexto adaptativo |
| RSC4 | Chain-of-Thought Verification | Verificación paso a paso |
| RSC5 | Pattern Matching Library | Biblioteca de patrones de errores |
| RSC6 | Multi-Stage Validation Pipeline | Pipeline de validación |
| RSC7 | Knowledge Extraction | Loop de aprendizaje continuo |
| RSC8 | Output Format Normalization | Formateo estándar |

### RSC9–RSC22: QA Transversal (16 módulos)

| Módulo | Nombre | Tipo | Trigger |
|--------|--------|------|---------|
| RSC9 | Self-Repair | Autocorrección | `self-repair` o `auto-repair` |
| RSC10 | Audit Ledger | Registro persistente | Todos los módulos QA |
| RSC11 | Divergence Check | Detección de discrepancias | `divergence` o `desviación` |
| RSC12 | Legacy Migration | Migración de obsoletos | `legacy` o `migración` |
| RSC13 | Manifest Integrity | Verificación de integridad | `manifest` o `integridad` |
| RSC14 | Spec-Gate | Validación pre-cambio | `spec` o `especificación` |
| RSC15 | Version Rollback | Gestión de versiones | `rollback` o `revertir` |
| RSC16 | Registry | Registro de módulos | `registry` o `registro` |
| RSC17 | Status Drift | Detección de discrepancias | `drift` o `desviación` |
| RSC18 | Backup Before Destructive | Backup antes de cambios | `backup` o `respaldo` |
| RSC19 | Repair/Recovery | Auto-recuperación | `repair` o `reparación` |
| RSC20 | Divergence Detection | Análisis divergencia | `divergence` o `desviación` |
| RSC21 | Retired Skills Migration | Migración obsoletos | `deprecated` o `obsoleto` |
| RSC22 | Manifest Verification Extended | Verificación extendida | `manifest` o `integridad` |
| RSC23 | Pre-emptive QA | Detección preventiva | `pre-emptive` o `preventiva` |
| RSC24 | Cross-Sync | Espejo inverso de M22 | `sync` o `cross-sync` |

### RSC25+: Interoperación avanzada

| Módulo | Nombre | Descripción |
|--------|--------|-------------|
| RSC25 | Version Locking | Espejo de M23 — control de compatibilidad |
| RSC26 | *(Reserved)* | Espacio reservado para evolución futura |
| RSC27 | Shared Context Cache | Espejo de M24 — ahorro de tokens |

## 4. Integración con mipa

| Módulo qa-guard | Módulo mipa | Mecanismo |
|----------------|-------------------|-----------|
| RSC24 Cross-Sync | M22 Cross-Sync | `cross_state.json` (shared state) |
| RSC25 Version Locking | M23 Harden Policy | Matriz de compatibilidad invertida |
| RSC27 Shared Context Cache | M24 Dynamic Context Cache | Misma estructura, misma zona |

Para más detalles, ver [`docs/cross-skill-architecture.md`](./docs/cross-skill-architecture.md).

## 5. Uso rápido

```
# Análisis QA completo
@software-qa-guard analyze {proyecto}

# Estándarización de estructura
@software-qa-guard standardize {proyecto}

# Plan de implementación
@software-qa-guard implement {proyecto} {plan}

# DOC-BATCH
@software-qa-guard doc-batch {rutas_de_documentos}

# Auditoría visual
@software-qa-guard visual-audit {url_imagen}

# Auto-reparación
@software-qa-guard self-repair {proyecto}
```

## 6. Palabras clave de activación

| Categoría | Términos |
|-----------|----------|
| QA general | `qa`, `audit`, `verify`, `verificar`, `auditoría` |
| Standa rd | `standa rd`, `estandariza`, `estructura`, `normalize` |
| Pre-emptive | `pre-emptive`, `preventiva`, `anticipa` |
| Sync | `sync`, `cross-sync`, `shared-state` |
| Version | `version-lock`, `compatibilidad`, `bloquear versión` |

## 7. Estado actual

| Componente | Versión | Estado |
|------------|---------|--------|
| QA Transversal | RSC9–RSC22 | ✅ Implementado |
| Estandarización | §7 | ✅ Implementado |
| Plan de Implementación | §8 | ✅ Implementado |
| DOC-BATCH | §12 | ✅ Implementado |
| Auditoría UI/UX | §11 | ✅ Implementado |
| Pre-emptive QA | RSC23 | ✅ Implementado |
| Cross-Sync | RSC24 | ✅ Implementado |
| Version Locking | RSC25 | ✅ Implementado |
| Shared Context Cache | RSC27 | ✅ Implementado |

## 8. Referencias

- **mipa:** [`@mipa`](https://github.com/unslothai/agents/tree/main/skills/mipa)
- **rsc-harness:** Patrón original absorbido
- **DOC-BATCH:** Procesamiento paralelo de documentos densos
