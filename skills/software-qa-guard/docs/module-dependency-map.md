# Mapa de Dependencias de Módulos

> **Skill:** software-qa-guard  
> **Versión:** 3.1.0  
> **Fecha:** 2026-11-21

---

## 1. Resumen de Módulos

| Módulo | Nombre | Descripción | Capa |
|--------|--------|-------------|------|
| RSC1 | Result Envelope | Salida auto-validada | Estructura |
| RSC2 | Token Scale | Gestión de recursos | Eficiencia |
| RSC3 | Dynamic Context Window | Contexto adaptativo | Eficiencia |
| RSC4 | Chain-of-Thought Verification | Verificación paso a paso | Validación |
| RSC5 | Pattern Matching Library | Biblioteca de patrones | Conocimiento |
| RSC6 | Multi-Stage Validation Pipeline | Pipeline de validación | Validación |
| RSC7 | Knowledge Extraction | Extracción y aprendizaje | Conocimiento |
| RSC8 | Output Format Normalization | Formato estándar | Estructura |
| RSC9 | Self-Repair | Autocorrección | Operativo |
| RSC10 | Audit Ledger | Registro persistente | Operativo |
| RSC11 | Divergence Check | Detección de discrepancias | Operativo |
| RSC12 | Legacy Migration | Migración de legado | Operativo |
| RSC13 | Manifest Integrity | Integridad de manifiesto | Integridad |
| RSC14 | Spec-Gate | Validación antes de cambio | Control |
| RSC15 | Version Rollback | Gestión de versiones | Operativo |
| RSC16 | Registry | Registro de módulos | Operativo |
| RSC17 | Status Drift Detection | Detección de deriva | Monitoreo |
| RSC18 | Backup Before Destructive | Backup antes de cambio | Integridad |
| RSC19 | Repair/Recovery | Recuperación de errores | Operativo |
| RSC20 | Divergence Detection | Detección de divergencia | Monitoreo |
| RSC21 | Retired Skills Migration | Migración de skills retiradas | Operativo |
| RSC22 | Manifest Verification Extended | Verificación extendida | Integridad |
| RSC23 | Pre-emptive QA | Detección preventiva | Operativo |
| RSC24 | Cross-Sync | Espejo inverso de M22 | Interoperación |
| RSC25 | Version Locking | Espejo de M23 | Interoperación |
| RSC27 | Shared Context Cache | Espejo de M24 | Interoperación |

## 2. Mapa de Dependencias

```
RSC25 (Version Locking)
  │
  │ ─── BLOQUEA TODA EJECUCIÓN SI FALLA ───
  │
  ▼
┌─────────────────────────────────────────────────────────┐
│                         FASE 0                           │
│  Pre-flight: RSC25 + RSC24 (Cross-Sync)                 │
│  - Verificar compatibilidad de versiones                  │
│  - Verificar estado compartido                            │
└─────────────────────────────────────────────────────────┘
  │
  ├── RSC8 (Output Format) ──→ Todos los outputs
  │
  ▼
┌─────────────────────────────────────────────────────────┐
│                     FASE 1: AUDITORÍA                     │
│  RSC6 (Pipeline) → RSC4 (COT Verification)              │
│  RSC1 (Result Envelope)                                 │
└─────────────────────────────────────────────────────────┘
  │
  ├── RSC16 (Registry) ──→ Conocer qué módulos están activos
  │
  ├── RSC13 (Manifest Integrity) ──→ Integridad del sistema
  │
  ├── RSC17 (Status Drift) ──→ Verificar estado real vs esperado
  │
  ▼
┌─────────────────────────────────────────────────────────┐
│                  FASE 2: CONTROL                         │
│  RSC14 (Spec-Gate) ──→ Validar antes de cambio           │
│  RSC18 (Backup) ──→ Respaldo antes de destructivo        │
│  RSC20 (Divergence) ──→ Detectar desviaciones            │
│  RSC11 (Divergence Check) ──→ Verificar plan             │
└─────────────────────────────────────────────────────────┘
  │
  ├── RSC5 (Pattern Matching) ──→ Patrones conocidos
  │
  ├── RSC10 (Audit Ledger) ──→ Registrar hallazgos
  │
  ▼
┌─────────────────────────────────────────────────────────┐
│                  FASE 3: REPUESTA                        │
│  RSC9 (Self-Repair) ──→ Auto-corregir                    │
│  RSC19 (Repair/Recovery) ──→ Recuperar errores           │
│  RSC15 (Version Rollback) ──→ Revertir versiones         │
└─────────────────────────────────────────────────────────┘
  │
  ├── RSC7 (Knowledge Extraction) ──→ Aprender de hallazgos
  │
  ├── RSC12 (Legacy Migration) ──→ Migrar legado
  │
  ├── RSC21 (Retired Skills Migration) ──→ Migrar retired
  │
  ▼
┌─────────────────────────────────────────────────────────┐
│                 FASE 4: MEJORA                          │
│  RSC2 (Token Scale) ──→ Optimizar recursos               │
│  RSC3 (Dynamic Context) ──→ Adaptar contexto             │
└─────────────────────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────────────────────┐
│             FASE 5: INTEROPERACIÓN                      │
│  RSC24 (Cross-Sync) ──→ Actualizar estado compartido     │
│  RSC27 (Shared Context Cache) ──→ Actualizar cache       │
└─────────────────────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────────────────────┐
│           FASE 6: PRE-EJECUCIÓN                         │
│  RSC23 (Pre-emptive QA) ──→ Verificar plan               │
│  ──→ Si falla → Bloquear fase → Corregir plan            │
└─────────────────────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────────────────────┐
│                FASE FINAL: EXPORT                       │
│  RSC24: Exportar cross_state.json                        │
│  RSC10: Exportar Audit Ledger                            │
│  RSC24: Exportar estado final a /archive                 │
└─────────────────────────────────────────────────────────┘
```

## 3. Matriz de Trigger

| Trigger | Módulos Activados |
|---------|-------------------|
| Inicio de sesión QA | RSC25, RSC24, RSC8, RSC16 |
| Palabra clave §2 | Ver trigger asociado |
| Pre-emptive QA | RSC23 |
| Cross-sync | RSC24 |
| Cambio destructivo | RSC18, RSC14, RSC13 |
| Hallazgo crítico | RSC9, RSC19, RSC10 |
| Divergencia >10% | RSC20, RSC11 |
| Fin de sesión | RSC24, RSC27 |
| Plan de implementación | RSC23 |

## 4. Dependencias Cruzadas con mipa

| Módulo qa-guard | ↔ Módulo mipa | Interacción |
|-----------------|-------------------|-------------|
| RSC24 | M22 | Cross-Sync bidireccional |
| RSC25 | M23 | Version Locking bidireccional |
| RSC27 | M24 | Shared Context Cache compartido |
| RSC23 | M21 | RSC23 verifica hallazgos de M21 |
| RSC9-RSC22 | RSC10 | Registro en Audit Ledger |

---

*Documento generado automáticamente a partir de SKILL.md de software-qa-guard.*
