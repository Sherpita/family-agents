## 13. MÓDULO QA-VISUAL — Auditoría UI/UX (Nuevo en v4.0)

### 13.1 Propósito
Auditoría visual y de usabilidad de interfaces de software. Detecta "señales de slop" (problemas sistemáticos de diseño) y genera recomendaciones accionables con diagnóstico de severidad.

### 13.2 Entrada
- `capturas_ui`: Rutas a imágenes de pantalla de la interfaz
- `descripcion_ui`: Descripción textual de la interfaz (si no hay capturas)
- Se activa con palabras clave: `visual`, `ui`, `ux`, `interfaz`, `diseño`, `layout`, `color`, `tipografía`, `audit visual`

### 13.3 Las 5 líneas de Dirección de Diseño

Antes de auditar cualquier interfaz, aplicar este framework de reflexión (mismo que MIPA-DIRECT adaptado):

```
1. INTENCIÓN: ¿Qué debe hacer el usuario en esta pantalla?
2. FLUJO: ¿Cuál es el camino más corto para completar la tarea?
3. ESCALA: ¿Qué elementos son primarios vs secundarios vs terciarios?
4. CONSTRAINTS: ¿Limitaciones técnicas o de espacio que afectan el diseño?
5. COHERENCIA: ¿Esta pantalla se alinea con el resto de la aplicación?
```

Ninguna recomendación se aplica hasta que estas 5 líneas estén respondidas.

### 13.4 9 Pases Secuenciales de UI

Cada auditoría QA-VISUAL sigue estos 9 pases en orden:

| Pase | Nombre | Qué se audita | Pregunta clave |
|------|--------|---------------|----------------|
| 1 | Spacing | Márgenes, padding, alineación | ¿El ritmo visual es consistente? |
| 2 | Color | Paleta, contraste, semántica | ¿Los colores comunican jerarquía? |
| 3 | Icons | Iconografía, reconocibilidad | ¿Los íconos son universales? |
| 4 | Copy | Microcopy, labels, placeholders | ¿El texto es accionable y claro? |
| 5 | Type | Tipografía, pesos, tamaños | ¿Hay escalas tipográficas definidas? |
| 6 | Layout | Grid, zones, agrupación | ¿Los elementos relacionados están juntos? |
| 7 | Details | Bordes, sombras, estados hover/focus | ¿Los detalles refinan sin distraer? |
| 8 | Visuals | Imágenes, ilustraciones, branding | ¿Los assets refuerzan la identidad? |
| 9 | Motion | Transiciones, animaciones, feedback | ¿Los movimientos guían la atención? |

**Formato de salida por pase:**
```
[Pase N: Nombre] → Hallazgo: {descripción} | Severidad: ⚪/🟡/🔴 | Acción: {sugerencia}
```

### 13.5 Las 12 Señales de Slop

Cada señal se evalúa como presente (❌), ausente (✅), o marginal (⚠️):

| # | Señal | Descripción | Severidad |
|---|-------|-------------|-----------|
| 1 | **Alignment chaos** | Elementos sin grid ni alineación visible | 🔴 |
| 2 | **Color soup** | >5 colores sin jerarquía ni sistema | 🔴 |
| 3 | **Font roulette** | >3 familias tipográficas sin razón | 🟡 |
| 4 | **Pixel stuffing** | Elementos demasiado juntos (<8px gap) | 🔴 |
| 5 | **Ghost elements** | Botas o links sin texto claro | 🟡 |
| 6 | **Inconsistent states** | Hover/focus/disabled no implementados | 🟡 |
| 7 | **Broken feedback** | Sin confirmación de acciones completadas | 🔴 |
| 8 | **Zonal confusion** | No se entiende dónde empieza/termina cada sección | 🟡 |
| 9 | **Size mismatch** | Elementos interactivos <44x44px (mobile) / <32x32px (desktop) | 🔴 |
| 10 | **Orphaned content** | Información sin contexto ni explicación | 🟡 |
| 11 | **Redundant controls** | Múltiples formas de hacer la misma acción | ⚪ |
| 12 | **Missing affordance** | Elementos no indican que son interactivos | 🟡 |

### 13.6 Diagnóstico Heavy/Light/No Slop

| Tipo | Señales ❌ | Interpretación | Acción |
|------|-----------|----------------|--------|
| Heavy Slop | ≥8 señales | Rediseño necesario | Reescritura completa de UI |
| Light Slop | 3-7 señales | Refinamiento posible | Pasos selectivos por pase |
| No Slop | ≤2 señales | Diseño sólido | Solo ajustes menores |

### 13.7 Formato de salida QA-VISUAL

```
## QA-VISUAL AUDIT - {nombre_proyecto}
**Fecha:** {date}
**Tipo de diagnóstico:** Heavy Slop / Light Slop / No Slop
**Capturas analizadas:** {count}

### 5 Líneas de Dirección de Diseño
1. INTENCIÓN: {respuesta}
2. FLUJO: {respuesta}
3. ESCALA: {respuesta}
4. CONSTRAINTS: {respuesta}
5. COHERENCIA: {respuesta}

### 9 Pases Secuenciales
[Pase 1: Spacing] → Hallazgo: ... | Severidad: 🟡 | Acción: ...
[Pase 2: Color] → Hallazgo: ... | Severidad: 🔴 | Acción: ...
...

### 12 Señales de Slop
| # | Señal | Estado | Notas |
|---|-------|--------|-------|
| 1 | Alignment chaos | ❌ | Elementos sin grid |
| 2 | Color soup | ✅ | Paleta consistente |
| ... | ... | ... | ... |

### Resumen de prioridades
- 🔴 Críticos (corregir antes de desplegar): {count}
- 🟡 Medios (mejora recomendada): {count}
- ⚪ Leves (sugerencia opcional): {count}
```

### 13.8 Reglas de comportamiento

- **NUNCA** recomendar cambios sin base en las 5 líneas de dirección de diseño.
- **SIEMPRE** priorizar usabilidad sobre estética.
- **SIEMPRE** especificar la severidad de cada hallazgo.
- **NO** imponer estilos subjetivos (dark vs light, etc.) sin justificación de usabilidad.
- **Respetar** el sistema de diseño existente si hay un design system documentado.
- **Sugerir** herramientas de validación (contrast checkers, layout inspectors).

---

