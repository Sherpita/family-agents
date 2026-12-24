# Filosofía de Implementación: software-qa-guard

> **Generado:** Fase 7 | **Módulo:** RSC1–RSC27

---

## 1. Filosofía Central

**software-qa-guard** no es un "linter" ni un "análisis estático". Es un **sistema de auditoría transversal** basado en la premisa de que la calidad del software es una propiedad emergente de múltiples dimensiones interdependientes.

### Principios

1. **Multidimensionalidad** — La calidad no se reduce a una métrica única. Se evalúa desde código, arquitectura, UI/UX, estructura y eficiencia.
2. **Pre-emptivo** — La mejor auditoría es la que detecta problemas ANTES de que ocurran (RSC23).
3. **Transversal** — No hay dimensión aislada. Los problemas en código afectan arquitectura; la arquitectura afecta UI/UX.
4. **Acciónable** — Cada hallazgo debe traducirse en una acción concreta. Sin acción, no es auditoría.
5. **Auto-reparable** — El sistema no solo detecta, sino que propone reparación (RSC19).

---

## 2. Diseño de Módulos

### Clasificación funcional

| Clase | Módulos | Rol |
|-------|---------|-----|
| **Detección** | RSC5, RSC15, RSC17, RSC20 | Identificar anomalías |
| **Evaluación** | RSC9, RSC21, RSC22 | Medir calidad cuantitativamente |
| **Verificación** | RSC4, RSC6, RSC11, RSC13 | Confirmar consistencia |
| **Reporte** | RSC1, RSC10, RSC14 | Documentar hallazgos |
| **Reparación** | RSC16, RSC19 | Proponer y aplicar correcciones |
| **Coordinación** | RSC23, RSC24, RSC25, RSC27 | Sincronización con mipa |

### Patrón de composición

```
RSC1 (Ledger) → RSC2 (Gate) → RSC3–RSC19 (Checks) → RSC10 (Report)
                    │                                       │
                    └── Si falla gate → RSC19 (Reparar) ────┘
```

---

## 3. Decisiones de Diseño

### ¿Por qué RSC23 (Pre-emptive QA) es un módulo independiente?

Porque **la detección post-factum tiene un costo multiplicado**:
- Detectar un problema de arquitectura DESPUÉS de implementar 10 archivos cuesta 10x más que antes.
- RSC23 analiza el plan/prompt/estructura ANTES de que cualquier archivo se cree.

### ¿Por qué RSC21 (Eval-Integrity) es imprescindible?

Porque sin verificación de integridad, **toda evaluación de calidad es potencialmente un falso positivo**. El "control arm" debe leer las respuestas evaluadas para detectar sesgo de confirmación.

### ¿Por qué RSC24 (Cross-Sync) es bidireccional?

Porque mipa y qa-guard no operan en una relación cliente-servidor, sino en un **bucle de retroalimentación**:
```
mipa genera plan → qa-guard audita → mipa ajusta → qa-guard re-verifica
```
Cada paso necesita el contexto del otro. Sin sync, el bucle se rompe.

---

## 4. Matriz de Priorización

| Prioridad | Módulos | Razón |
|-----------|---------|-------|
| **Críticos** | RSC2, RSC4, RSC5, RSC9, RSC21, RSC23 | Sin ellos, la auditoría es inútil |
| **Importantes** | RSC1, RSC3, RSC6, RSC10, RSC17, RSC20 | Sin ellos, la auditoría es incompleta |
| **Deseables** | RSC7, RSC8, RSC11–RSC16, RSC18 | Sin ellos, la auditoría es menos precisa |
| **Estratégicos** | RSC24, RSC25, RSC27, RSC29, RSC30 | Sin ellos, la interoperabilidad falla |

---

## 5. Evolución Futura

### RSC28 — Feedback Loop Automation
Automatizar la retroalimentación: cuando qa-guard detecta un problema, mipa debe recibir la corrección automáticamente y re-ejecutar.

### RSC29 — Quality Dashboard
Generar un dashboard visual de calidad que muestre tendencias históricas y métricas comparativas entre versiones.

### RSC30 — Predictive QA
Usar ML para predecir dónde es más probable que surjan problemas, basándose en patrones históricos de proyectos similares.
