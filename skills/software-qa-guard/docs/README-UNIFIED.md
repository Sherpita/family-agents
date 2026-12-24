# software-qa-guard — README Unificado

> **Skill:** @software-qa-guard | **Versión:** 3.1.0 | **Tipo:** Auditoría transversal QA + Estandarización

---

## ¿Qué es?

**software-qa-guard** es un agente de auditoría transversal que evalúa proyectos de software desde una perspectiva **multidimensional**: código, arquitectura, UI/UX, estructura y eficiencia.

Es un módulo de **verificación** que complementa a mipa (orquestación cognitiva), proporcionando feedback objetivo sobre la calidad del trabajo realizado.

---

## Módulos (RSC1–RSC27)

| ID | Módulo | Función |
|----|--------|---------|
| RSC1 | Audit Ledger | Registro de auditorías |
| RSC2 | Quality Gate | Control de calidad mínimo |
| RSC3 | Pattern Matcher | Coincidencia de patrones |
| RSC4 | Cross-Check | Verificación cruzada |
| RSC5 | Error Detector | Detección de errores |
| RSC6 | Consistency Checker | Verificación de consistencia |
| RSC7 | UI/UX Analyzer | Análisis de UI/UX |
| RSC8 | Performance Review | Revisión de rendimiento |
| RSC9 | Code Quality | Evaluación de código |
| RSC10 | Audit Report | Generación de reportes |
| RSC11 | Compliance Audit | Auditoría de cumplimiento |
| RSC12 | Architecture Review | Revisión de arquitectura |
| RSC13 | Dependency Check | Verificación de dependencias |
| RSC14 | Documentation Audit | Auditoría de documentación |
| RSC15 | Security Scan | Escaneo de seguridad |
| RSC16 | Refactoring Advisor | Asesor de refactorización |
| RSC17 | Status Drift | Detección de desviaciones |
| RSC18 | Test Coverage | Cobertura de pruebas |
| RSC19 | Repair/Recovery | Reparación y recuperación |
| RSC20 | Divergence Detection | Detección de divergencias |
| RSC21 | Eval-Integrity | Verificación de integridad de evaluaciones |
| RSC22 | Behavior Scoring | Puntuación de comportamiento |
| RSC23 | Pre-emptive QA | Auditoría preventiva |
| RSC24 | Cross-Sync | Sincronización cross-skill |
| RSC25 | Version Locking | Bloqueo de versiones |
| RSC26 | — | *No implementado* |
| RSC27 | Shared Context Cache | Caché compartido de contexto |

---

## Integración con mipa

### Interfaz principal: cross_state.json

Ambas skills comparten un **state cache** que permite:
- **M22 (mipa) ↔ RSC24 (qa-guard):** Sincronización de estado
- **M23 (mipa) ↔ RSC25 (qa-guard):** Version locking
- **M24 (mipa) ↔ RSC27 (qa-guard):** Shared context cache

```json
{
  "mipa": { "plan": "...", "version": "2.0.0" },
  "qa": { "findings": [], "quality_score": 0.85 },
  "shared": { "last_sync": "2025-01-01T00:00:00Z" }
}
```

### Arquitectura de integración

```
mipa (plan/prompt) → software-qa-guard (auditoría) → feedback → mipa (ajuste)
    │                                                        │
    └────────────── cross_state.json (compartido) ──────────┘
```

---

## Cómo usar

### Instalación
No requiere instalación. Se usa directamente desde el catálogo de skills.

### Activación
Mencionar `@software-qa-guard` en la conversación.

### Estructura de salida
- **QA Report** (resumen ejecutivo)
- **Detailed Analysis** (análisis por dimensión)
- **Recommendations** (acciones concretas)
- **Evidence** (artefactos generados)

---

## Casos de uso

1. **Auditar proyectos mipa** — Verificar que la orquestación es coherente
2. **Validar arquitectura** — Asegurar que los componentes se integran correctamente
3. **Control de calidad** — Validar código, documentación, tests
4. **Cross-skill sync** — Mantener mipa y qa-guard sincronizados
5. **Benchmark** — Comparar versiones y medir mejora continua

---

## Evolución

| Versión | Cambio |
|---------|--------|
| V3.0.0 | Módulos RSC1–RSC20 base |
| V3.1.0 | RSC21–RSC27 (absorción de rsc-harness) |

**Próximo objetivo:** RSC28 — Feedback Loop Automation.
