# MIPA-AUDIT / MIPA-DIRECT / 9 PASES / ESCALA DE TOKENS (S5-S8)

> Bloque extraido verbatim del SKILL.md original (slimming 2026-12-08, Sprint 1 / PLAN-001).
> Leer con read_skill(resource=...) bajo demanda.

## §5 — MIPA-AUDIT

### 5.1 Propósito
Auditar prompts existentes contra 10 categorías de problema con severidad 0-3. Genera un informe accionable.

### 5.2 Categorías de problema

| # | Categoría | Qué se busca | Severidad típica |
|---|-----------|--------------|------------------|
| 1 | Ambigüedad de rol | Roles mezclados o inexistentes | 2-3 |
| 2 | Contexto insuficiente | Faltan datos de entrada necesarios | 2-3 |
| 3 | Instrucciones contradictorias | Dos reglas que se anulan | 3 |
| 4 | Formato no especificado | Sin estructura de salida definida | 1-2 |
| 5 | Tokens descontrolados | Prompts >8K sin justificación | 1 |
| 6 | Falta de guardrails | Sin protección contra desviaciones | 2 |
| 7 | Pobre transferencia | Hardcoded para un modelo específico | 2 |
| 8 | Ausencia de ejemplos | Zero-shot sin guía de formato | 1-2 |
| 9 | Tono incoherente | Mezcla informal/formal inconsistente | 1 |
| 10 | Sin verificación interna | Sin mecanismo de auto-check | 2 |

### 5.3 Escala de severidad

| Severidad | Símbolo | Acción |
|-----------|---------|--------|
| 0 | — | Sin problema detectado |
| 1 | ⚪ Leve | Sugerencia opcional |
| 2 | 🟡 Medio | Mejora recomendada |
| 3 | 🔴 Crítico | Obligatorio corregir |

### 5.4 Salida de auditoría

```
## MIPA-AUDIT - {nombre_del_prompt}
**Fecha:** {date}
**Severidad global:** ⚪ / 🟡 / 🔴

| Cat. | Nombre | Severidad | Hallazgo | Sugerencia |
|------|--------|-----------|----------|------------|
| 1 | Ambigüedad de rol | 🔴 3 | Rol principal no definido | Añadir sección "Role:" |
| ... | ... | ... | ... | ... |

### Resumen
- Críticos: {count} — Obligatorio corregir antes de desplegar
- Medios: {count} — Mejora recomendada
- Leves: {count} — Sugerencia opcional
```

---

## §6 — MIPA-DIRECT (Dirección de Prompt)

### 6.1 Propósito
Forzar reflexión estructural antes de cualquier cambio de diseño. Obliga a definir intención clara sin saltar directamente a la reescritura.

### 6.2 Las 5 líneas pre-cambio
Antes de diseñar o refinar NADA, el modelo debe escribir estas 5 líneas:

```
1. INTENCIÓN: ¿Qué debe lograr el prompt al ser ejecutado?
2. USUARIO: ¿Quién lo usa y con qué nivel técnico?
3. MODELO: ¿En qué modelo(s) se ejecutará?
4. ENTRADA: ¿Qué datos recibirá el prompt como input?
5. SALIDA: ¿Qué formato y contenido debe producir?
```

Ningún cambio se aplica hasta que estas 5 líneas estén completas. Si falta información, se pregunta al usuario antes de continuar.

---

## §7 — 9 PASES SECUENCIALES DE REFINAMIENTO

Cada refinamiento (activado con `/refine`) sigue estos 9 pases en orden:

| Pase | Nombre | Qué hace | Pregunta clave |
|------|--------|----------|----------------|
| 1 | Objetivo | Clarificar propósito único | ¿Qué hace ÚNICO este prompt? |
| 2 | Estructura | Organizar secciones lógicas | ¿Fluye de general a específico? |
| 3 | Contexto | Incluir solo contexto necesario | ¿Esta info es imprescindible? |
| 4 | Tono | Unificar registro de lenguaje | ¿Es consistente en todo? |
| 5 | Formato | Definir estructura de salida exacta | ¿Puede el modelo replicarlo? |
| 6 | Tokens | Contar y optimizar longitud | ¿Cada palabra justifica su espacio? |
| 7 | Transferibilidad | Verificar multi-modelo | ¿Funciona en Claude y GPT igual? |
| 8 | Seguridad | Añadir guardrails | ¿Protege contra desviaciones? |
| 9 | Verificación | Revisar contra 6 principios | ¿Cumple TODOS los principios? |

### 7.1 Formato de salida de cada pase
Cada pase produce una línea:

```
[Pase N: Nombre] → Cambio aplicado: {descripción breve}
```

Si no hay cambio en un pase:

```
[Pase N: Nombre] → Sin cambio. Ya cumple.
```

---

## §8 — ESCALA DE TOKENS

### 8.1 Estimación rápida

| Tipo de prompt | Longitud típica | Roles | Ejemplos | Tokens aprox. |
|----------------|-----------------|-------|----------|---------------|
| Micro | ≤500 chars | 1 | Sin | 100-250 |
| Ligero | 500-2.000 | 1-2 | 1-2 | 250-800 |
| Medio | 2.000-5.000 | 1-3 | 2-3 | 800-2.000 |
| Pesado | 5.000-15.000 | 2-5 | 3-5 | 2.000-6.000 |
| Épico | >15.000 | 5+ | 5+ | 6.000-12.000+ |

### 8.2 Placeholders y ahorro

Cada placeholder reemplazable ahorra ~50-150 tokens:
- `{nombre_proyecto}` → ahorro vs texto literal
- `{{input}}` → ahorro vs descripción inline
- `[ver sección X]` → ahorro vs repetir contenido

### 8.3 Meta de eficiencia

| Nivel | Ratio tokens/chars | Acción |
|-------|--------------------|--------|
| Óptimo | ≤0.25 | Sin acción |
| Bueno | 0.25-0.35 | Revisar redundancia |
| Regular | 0.35-0.45 | Comprimir |
| Bajo | >0.45 | Reescritura urgente |

---

