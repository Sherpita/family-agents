---
name: ui-ux-pro-max
version: 0.4.0
description: '> Diseño UI/UX profesional para proyectos de software — Design System
  Engine, Component Architecture, Theming/i18n, Accesibilidad, Motion Design, y UI
  Validation. Completamente interoperable con mipa y software-qa-guard via skill_state/interop_state.json (CONTRACT v2.11.0).
  Compatible con Unsloth Desktop (text-only workflow). Catálogo local busable con motor Python: 80 estilos, 194 palettes, 74 font pairings, 141 UX guidelines, 25 charts, 20 presets GSAP, 105 iconos, 1934 Google Fonts y 23 stacks (incl. PySide6/QSS); modos --design-system, --tokens, --persist y --preview (ver §16).'
---
<!-- interop-bootstrap v1 -->
<!-- Gestionado por el kit interop (CONTRACT v2.4 §17). Inyectado/reparado por
     ensure.py --apply-hooks; sobrevive a ediciones de SKILL.md; si se borra, se repara.
     Kit: ~/.agents/interop -->

- Al usar esta skill en un proyecto con kit interop: comprueba el contexto con
  `ensure.py <ruta-del-proyecto>` (o `skill_pointers.py report <ruta>`).
- El estado canon vive en `skill_state/` del proyecto; no reinventar ni duplicar.

# UI/UX Pro Max — Design System Engine
**Versión:** 1.0.0
**Alcance:** Cualquier proyecto de software con interfaz (Qt, web, CLI, GUI)
**Tipo:** Motor de diseño UI/UX profesional — sistema completo
**Compatibilidad:** Unsloth Desktop (workflow de texto), mipa, software-qa-guard

---

## 0. CONTRATO DE INTEROPERABILIDAD (UI/UX Pro Max ⇄ mipa ⇄ software-qa-guard)

El canónico es `CONTRACT.md` (CONTRACT §0: única fuente de verdad de la interoperabilidad). Esta sección es el espejo operativo de UI/UX Pro Max: los cambios se aplican a las tres skills simultáneamente para mantener coherencia, sin divergir nunca del canónico.

### 0.1 Estado compartido — `skill_state/interop_state.json` (schema `universal-state/2.2`)

Se usa la misma estructura que mipa (§M22) y QA-Guard (§RSC24). UI/UX Pro Max lee/escribe la zona:

> **Nota CONTRACT v2.11.0**: el schema canónico define las zonas `core`, `mipa`, `qa`, `buscatron`, `skills`, `project`, `project_profiles` e `interop` (CONTRACT §2). La zona `ui.*` de esta tabla **ya está incluida en el canónico** desde universal-state/2.2 (CONTRACT §2, formalizada por U1 en Sprint 4). Sus puentes (locks en `core.active_locks`, findings UI en `qa.open_findings_ui`) ya viven en zonas canónicas.

| Zona | Propietario | Qué escribe UI/UX |
|------|-------------|--------------------|
| `mipa.*` | mipa | Lectura (design_intent, prompt_style) |
| `qa.*` | QA-Guard | Lectura (open_findings_ui, visual_severity) |
| `skills.*` | skill-creator | Lectura |
| `core.*` | Coordinador | Lectura de locks, escritura de `last_ui_sync` |
| `project.*` | Compartido | Lectura de fase actual |
| **`ui.*`** | **UI/UX Pro Max** | **Escritura principal** |
| `buscatron.*` | Research | Lectura |
| `project_profiles` | Kit (install.py) | Lectura (registro de perfiles opcionales) |
| `interop` | Kit (contract.py) | Lectura (`last_event_id`, `open_findings`, `open_conflicts`) |

**Zona `ui.*` schema:**
```json
{
  "version": "1.0.0",
  "design_system": {
    "exists": false,
    "tokens_count": 0,
    "components_count": 0,
    "last_updated": null
  },
  "current_phase": "audit|design|implement|validate",
  "open_findings": 0,
  "last_module": null,
  "sync_count": 0,
  "status": "idle|active|locked"
}
```

**Propiedad de zona UI/UX:**
| Zona | Dueño | Lectores |
|------|-------|----------|
| `ui.*` | ui-ux-pro-max | mipa, qa, buscatron, skills |
| `core.*` | Coordinador central | Todas |
| `project.*` | Compartido (first-write wins) | Todas |

**Protocolo de lock UI/UX:**
1. Antes de acciones destructivas en diseño (reestructurar componentes, cambiar tokens), adquirir lock en `core.active_locks` con timeout 24h.
2. Locks cruzados con mipa (diseño de prompts que afectan UI) y QA-Guard (validación UI): resolver conflict antes de proceder.
3. Verificar `ui.status != locked` antes de módulos UI.

### 0.2 Trigger compartido — palabras clave UI/UX

| Trigger | Acciona |
|---------|---------|
| `ui`, `ux`, `interfaz`, `diseño`, `layout`, `componente` | UI/UX Pro Max |
| `visual`, `audit visual`, `slop`, `color`, `tipografía` | software-qa-guard (QA-VISUAL) |
| `design`, `dirección`, `5-líneas` | mipa (M6) |
| `sync`, `cross-sync`, `shared-state` | Cross-Sync universal |
| `pre-ejecución`, `preventiva` | QA-Guard (RSC23 pre-vuelo) |
| `cache`, `reutiliza` | QA-Guard (RSC27) |

### 0.3 Secuencia orquestada — Flujo de 3 skills

Cuando se detecta un problema UI/UX, el flujo orquestado es:

```
1. UI/UX Pro Max detecta → produce diagnóstico (severidad + hallazgos)
2. mipa refina los prompts/instrucciones de diseño (M2 + M6)
3. software-qa-guard valida la implementación (QA-VISUAL + RSC23)
4. Cross-Sync actualiza interop_state.json con resultados
```

**Mantener la secuencia:** cada skill opera en su dominio sin cruzar responsabilidades.

### 0.4 Audit trail compartido

Todos los hallazgos UI/UX se registran en `audits/ui_audit_{timestamp}.md` siguiendo el formato de QA-Guard §7.7. Todos los cambios de diseño se registran en updates/CHANGELOG.md siguiendo MIPA §M12.

### 0.5 Version Locking con mipa y QA-Guard

| ui-ux-pro-max | mipa mínimo | qa-guard mínimo | Acción si no se cumple |
|---------------|------------------|-----------------|------------------------|
| 1.0.x         | 2.2.x            | 4.5.0+          | Bloqueo — actualizar |
| 0.9.x         | 2.1.x            | 4.0.0+          | Advertencia + lock |

**No se ejecuta si:** no hay proyecto activo, o `ui.status == locked` por otra sesión.

---

## 1. PROPÓSITO

Motor de diseño UI/UX profesional que:
1. **Define** Design Systems (tokens, componentes, patterns, variables)
2. **Arquitectura** componentes de interfaz reutilizables y escalables
3. **Tematiza** con theming, i18n, y responsive design
4. **Audita** accesibilidad (WCAG), consistencia visual, y UX
5. **Genera** especificaciones de implementación técnica
6. **Opera en workflow de texto** (compatible con Unsloth Desktop sin necesidad de archivos visuales)
7. **Consulta** el catálogo local busable (36 CSVs) con el motor Python `scripts/search.py` — ver §16

> **Nota clave para Unsloth Desktop:** toda la skill opera con especificaciones textuales, estructura de componentes como descripción, tokens JSON, y matrices de diseño. No requiere capturas de pantalla ni renderizado visual.

---

## 2. TRIGGER

- **Palabras clave UI/UX:** `ui`, `ux`, `interfaz`, `diseño`, `layout`, `componente`, `widget`, `panel`, `ventana`, `diseño de interfaz`, `estilizar`, `tema`, `skin`, `responsive`, `accessibility`, `a11y`
- **Palabras clave design system:** `tokens`, `design tokens`, `variables CSS`, `colors`, `typography`, `spacing`, `radii`, `shadows`, `breakpoints`
- **Palabras clave component:** `componente`, `widget`, `panel`, `modal`, `dialog`, `toolbar`, `menu`, `dropdown`, `button`, `input`, `table`, `card`, `form`, `grid`, `sidebar`, `navbar`
- **Palabras clave theming:** `tema`, `skin`, `dark mode`, `light mode`, `theming`, `color scheme`, `palette`
- **Palabras clave i18n:** `internacionalización`, `i18n`, `traduc`, `locale`, `l10n`, `multilenguaje`
- **Palabras clave accesibilidad:** `accessibility`, `a11y`, `WCAG`, `contraste`, `focus`, `navegación teclado`, `screen reader`, `ARIA`
- **Palabras clave motion:** `animación`, `motion`, `transición`, `easing`, `micro-interaction`
- **Trigger automático:** después de que mipa refina un prompt de diseño (M2 → UI/UX), después de QA-Guard valida una fase de implementación UI (Fase 3+8).

---

## 3. CONTRATO DE ENTRADA

El prompt/activación debe contener:

| Campo | Obligatorio | Descripción |
|-------|-------------|-------------|
| `nombre_proyecto` | Sí | Nombre del proyecto |
| `ruta_proyecto` | Sí | Ruta al root del proyecto |
| `stack` | Sí | Stack UI (Qt, Tkinter, web, CLI, etc.) |
| `tipo_interfaz` | Sí | `gui` / `web` / `cli` / `mixed` |
| `versión_actual` | No | Versión actual del proyecto |
| `design_system_existente` | No | sí/no + ruta al archivo |
| `componentes_actuals` | No | Lista de componentes implementados |
| `problema_ui` | No | Descripción del problema UI/UX a resolver |
| `contexto_mipa` | No | Extracto del prompt refinado por mipa |
| `contexto_qa` | No | Extracto de hallazgos QA-VISUAL |

---

## 4. FLUJO DE EJECUCIÓN

### 4.0 Catálogo local + motor (v0.2.0)

Antes de diseñar a mano en cualquier fase UI, consultar el catálogo local (data/) con el motor Python stdlib (`scripts/search.py`):

- **Proyecto/página nueva** → `--design-system` (dirección visual completa: estilo, paleta, tipografía, landing, anti-patterns) + `--persist --output-dir <project-root>` (MASTER.md + pages/ en el proyecto, nunca en canon).
- **Cambio puntual** → `--domain <dominio>` (12 dominios: product, style, color, typography, google-fonts, chart, ux, landing, icons, gsap, react, web).
- **Implementación** → `--stack <stack>` (23 stacks; incluye `pyside6-qss` para desktop Qt).
- **Tokens exportables** → `--tokens dtcg|css`, `--preview` opcional, dials `--variance`/`--motion`/`--density`, RTL `--rtl`.

Reglas del contrato de consulta, políticas de 0-resultados y comandos completos: §16.

### 4.1 Fase 1 — Auditoría UI/UX (si hay problema declarado)

1. **Identificar** tipo de interfaz y stack.
2. **Evaluar** contra 6 dimensiones de diseño (ver §5).
3. **Generar** reporte con severidad (0-3).
4. **Produccionar** plan de mejoras con prioridades.
5. **Registrar** en `audits/ui_audit_{timestamp}.md`.

### 4.2 Fase 2 — Diseño de Design System

Si no existe o necesita actualización:

1. **Tokens:** colores, tipografía, espaciado, radii, sombras, breakpoints.
2. **Componentes:** estructura, estados, interacciones, accesibilidad.
3. **Patterns:** layouts, formularios, navegación, feedback, loading states.
4. **Variables CSS / Qt stylesheets / configuración según stack.**
5. **Exportar** a `src/{package}/design_system/` como código + JSON + documentación.

### 4.3 Fase 3 — Arquitectura de Componentes

Para cada componente UI:

1. **Estructura:** jerarquía de widgets/elementos, layout manager.
2. **Estados:** default, hover, active, disabled, error, loading, success.
3. **Interacciones:** eventos, validación, feedback.
4. **Accesibilidad:** roles ARIA, focus management, keyboard nav.
5. **Responsivo:** breakpoints, adaptación.
6. **Generar** especificación técnica detallada.

### 4.4 Fase 4 — Theming y Personalización

1. **Paleta base:** primary, secondary, accent, neutral, semantic (success, warning, error, info).
2. **Tema oscuro/claro:** transformación de tokens.
3. **Escala de escala:** tipografía responsive (modular scale).
4. **Configuración de skins:** sistema de temas seleccionables.
5. **Validación de contraste:** WCAG AA mínimo, AAA recomendado.

### 4.5 Fase 5 — Integración con mipa y QA-Guard

1. **Cross-Sync:** actualizar `interop_state.json` con hallazgos UI.
2. **Enviar a mipa:** requests de refinamiento de prompts de diseño (M2).
3. **Enviar a QA-Guard:** solicitudes de validación visual (QA-VISUAL + RSC23).
4. **Recibir:** resultados de ambos, integrar en plan de implementación.

---

## 5. DIMENSIONES DE AUDITORÍA UI/UX

Evaluación de 6 dimensiones con matriz de 12 señales:

| Dimensión | Qué evalúa | Señales |
|-----------|-----------|---------|
| **D1 — Consistencia** | Estilo visual uniforme | Colores, tipografía, espaciado, radii, alineación |
| **D2 — Jerarquía** | Orden visual de importancia | Tamaño, peso, color, posición, whitespace |
| **D3 — Feedback** | Respuesta a acciones del usuario | Estados, animaciones, mensajes, loading |
| **D4 — Accesibilidad** | Uso inclusivo | Contraste, navegación teclado, labels, screen reader |
| **D5 — Eficiencia** | Minimizar pasos cognitivos | Clics mínimos, atajos, shortcuts, predictibilidad |
| **D6 — Resiliencia** | Comportamiento en errores | Validación, estados de error, recovery, empty states |

**Señales de slop visual (heredado de QA-Guard §13, expandido):**
1. Sin tema definido (diseño "default")
2. Mezcla de estilos sin sistema
3. Sin contraste WCAG
4. Sin estados de componentes
5. Sin feedback visual de acciones
6. Layout roto en pantallas pequeñas
7. Sin jerarquía tipográfica
8. Sin manejo de estados vacíos/error
9. Navegación inconsistente
10. Sin responsive design
11. Micro-interacciones ausentes
12. Duplicación de patrones de UI

> **Reglas operativas completas (v0.2.0):** el catálogo incluye 141 UX guidelines priorizadas (10 categorías) y el checklist pre-entrega canónico en `references/quick-reference.md` y `references/pro-rules.md` — consultarlos en la Fase 1 (auditoría) y como gate final de M-UI7. Contrato de consulta y ejemplos: §16.
> **Español (cont. 39):** las dos guías tienen equivalentes ES — `references/quick-reference.es.md` y `references/pro-rules.es.md` (misma estructura, sello sha256 de la fuente EN). Para output ES-nativo carga el equivalente en español (mismo directorio `references/`); ante divergencia, manda la versión EN.

---

## 6. DESIGN TOKENS — ESPECIFICACIÓN

### 6.1 Jerarquía de tokens

```
├── colors/
│   ├── primary/
│   │   ├── 50, 100, 200, ..., 900
│   │   └── main, contrast
│   ├── secondary/
│   ├── accent/
│   ├── neutral/
│   │   ├── 50, 100, 200, ..., 900
│   │   └── solid, soft, raised
│   └── semantic/
│       ├── success, warning, error, info
│       └── per-status: surface, border, text, icon
├── typography/
│   ├── font-family: primary, secondary, mono
│   ├── font-size: xs, sm, base, lg, xl, 2xl, 3xl, 4xl
│   ├── font-weight: regular, medium, semibold, bold
│   └── line-height: tight, normal, relaxed
├── spacing/
│   ├── 0, 1(4px), 2(8px), 3(12px), 4(16px), 6(24px), 8(32px), 12(48px), 16(64px)
├── radii/
│   ├── none, sm, base, lg, xl, 2xl, full
├── shadows/
│   ├── sm, base, md, lg, xl, 2xl, inner, none
└── breakpoints/
    ├── sm (640px), md (768px), lg (1024px), xl (1280px), 2xl (1536px)
```

### 6.2 Formato de exportación

Cada stack genera sus propios formatos:

**CSS Variables:**
```css
:root {
  --color-primary-50: #eff6ff;
  --color-primary-main: #3b82f6;
  --font-family-primary: 'Inter', sans-serif;
  --spacing-4: 1rem;
}
```

**Qt Stylesheet (QSS):**
```css
/* Color tokens */
QMainWindow { background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
  stop:0 var(--color-primary-50), stop:1 var(--color-neutral-50)); }
QPushButton {
  background-color: var(--color-primary-main);
  border-radius: var(--radii-base);
  color: var(--color-neutral-1000);
}
```

**JSON (universal):**
```json
{
  "colors": {
    "primary": { "main": "#3b82f6", "50": "#eff6ff" }
  },
  "typography": {
    "font_family": "Inter",
    "size_base": "1rem"
  }
}
```

**Tkinter (Python):**
```python
COLORS = {
    "primary_main": "#3b82f6",
    "neutral_50": "#f9fafb",
    "error_main": "#ef4444",
    "text_primary": "#111827",
}
FONTS = {
    "body": ("Segoe UI", 10),
    "heading": ("Segoe UI", 12, "bold"),
}
SPACING = {"sm": 4, "base": 8, "lg": 16, "xl": 24}
```

---

## 7. ARQUITECTURA DE COMPONENTES

### 7.1 Estructura de especificación de componente

```markdown
## {ComponentName}
**Tipo:** `{Button | Input | Modal | Table | Card | Form | Navbar | Sidebar | ...}`
**Stack:** `{Qt | Web | Tkinter | CLI | Mixed}`
**Estado:** `{draft | approved | implemented | deprecated}`

### Estructura
```
{Widget/Element hierarchy}
```

### Estados
| Estado | Descripción | Estilos |
|--------|------------|---------|
| default | Estado normal | tokens |
| hover | Cursor sobre | hover tokens |
| active | Presionado/focado | active tokens |
| disabled | No interactuable | disabled tokens |
| error | Validación fallida | error tokens |
| loading | Operación en curso | spinner/progress |

### Interacciones
- Eventos: `on_click`, `on_change`, `on_focus`, `on_blur`, ...
- Validación: reglas, mensajes, timing
- Feedback: toast, inline, modal

### Accesibilidad
- Role ARIA / Qt accessible role
- Focus management
- Keyboard navigation
- Screen reader labels
- Tab order

### Responsive
- Breakpoints de adaptación
- Layout shifts
- Contenido oculto/mostrado

### Código de ejemplo
```{stack}
{código}
```
```

### 7.2 Componentes comunes por stack

**Qt (PySide6/PyQt6):**
- QMainWindow / QWidget base
- QPushButton, QComboBox, QSpinBox, QSlider
- QTableWidget, QTreeWidget, QListView
- QFileDialog, QInputDialog, QMessageBox
- QMenu, QToolBar, QStatusBar
- Custom: Cards, Panels, Widgets animados

**Web (HTML/CSS/JS):**
- Form elements, buttons, inputs
- Tables, cards, modals, dialogs
- Navbars, sidebars, toolbars
- Loading spinners, progress bars
- Toasts, notifications

**Tkinter:**
- Frame, Label, Button, Entry, Text
- Menubutton, Combobox (ttk)
- Treeview, Progressbar
- Dialog (tkinter.filedialog)

**CLI (Rich/Textual):**
- Panels, Tables, Columns
- Progress, Spinner
- Log, Text UI panels
- Keybindings

### 7.3 Patrón de implementación

```
src/{package}/ui/
├── components/           # Componentes individuales
│   ├── __init__.py
│   ├── button.py
│   ├── input.py
│   ├── card.py
│   ├── modal.py
│   ├── table.py
│   ├── navbar.py
│   └── sidebar.py
├── layouts/              # Layouts compuestos
│   ├── main_window.py
│   ├── settings_panel.py
│   └── dashboard.py
├── design_system.py      # Import central de tokens
├── theming.py            # Gestión de temas
├── translations/         # i18n
│   ├── es.json
│   ├── en.json
│   └── pt.json
└── __init__.py
```

---

## 8. MÓDULOS UI/UX

### M-UI1 — Design Token Engine

Genera, valida y exporta tokens del sistema de diseño.

**Entrada:** descripción de colores, tipografía, espaciado, stack.
**Salida:** archivo JSON + código nativo (CSS/QSS/Tkinter).
**Validación:** contraste WCAG AA (ratio ≥4.5:1), consistencia de paleta, escalabilidad.

### M-UI2 — Component Generator

Genera especificaciones completas de componentes UI desde descripción textual.

**Entrada:** tipo de componente, nombre, contexto de uso.
**Salida:** especificación completa (§7.1), código de ejemplo, documentación.
**Validación:** todos los estados definidos, accesibilidad cubierta, responsive considerado.

### M-UI3 — Theme Engine

Gestiona theming oscuro/claro y personalizaciones.

**Entrada:** paleta base, preferencia de tema, modo forzado.
**Salida:** CSS variables dual, QSS dual, Tkinter theme dict.
**Validación:** contraste en ambos modos, transición suave, consistencia.

### M-UI4 — i18n Manager

Gestiona internacionalización de textos de UI.

**Entrada:** diccionario de claves, locales soportados.
**Salida:** archivos de traducción (JSON/Qt `.ts`/i18n `.po`).
**Validación:** todas las claves traducidas, fallback a inglés, no truncamiento.

### M-UI5 — Accessibility Auditor

Auditoría de accesibilidad WCAG 2.1 AA.

**Entrada:** descripción/componentes UI, capturas (si disponible).
**Salida:** checklist WCAG con hallazgos, severidad, recomendaciones.
**Checklist:**
- [ ] 1.1.1 Non-text Content (imágenes con alt)
- [ ] 1.4.3 Contrast Minimum (4.5:1 texto, 3:1 UI)
- [ ] 1.4.4 Resize Text (200% sin pérdida)
- [ ] 2.1.1 Keyboard (todo accesible por teclado)
- [ ] 2.4.3 Focus Order (secuencia lógica)
- [ ] 2.4.7 Focus Visible (indicador visible)
- [ ] 3.1.1 Language (idioma de página definido)
- [ ] 4.1.2 Name Role Value (nombres de componentes)

### M-UI6 — Motion Designer

Especifica animaciones y micro-interacciones.

**Entrada:** componente, acción, feedback requerido.
**Salida:** CSS transitions, Qt QPropertyAnimation, Tkinter after().
**Principios:**
- Duración: 150-300ms (micro), 300-500ms (macro)
- Easing: ease-out para entrada, ease-in para salida
- No más de 2 animaciones simultáneas
- Respetar `prefers-reduced-motion`

### M-UI7 — Design System Validator

Valida la consistencia y calidad del design system implementado.

**Entrada:** ruta a diseño actual.
**Salida:** informe de consistencia con severidad.
**Checks:**
- Todos los componentes usan tokens (no colores hardcodeados)
- Jerarquía tipográfica consistente
- Espaciado sistemático (múltiplos de 4px)
- Radii consistentes
- Sombras coherentes
- Breakpoints definidos

### M-UI8 — Spec-Gate UI

Antes de implementar cualquier cambio UI, ejecutar Spec-Gate UI:

```
SPEC-GATE UI CHECKLIST:
1. ¿El cambio tiene especificación de diseño clara?
2. ¿Se mantiene la consistencia con el design system?
3. ¿Se mantiene la accesibilidad (WCAG)?
4. ¿Los tokens afectados están en el sistema centralizado?
5. ¿Se han definido todos los estados del componente?
6. ¿Hay impacto en la i18n?
7. ¿La implementación cabe en el budget de tokens actual?
```

Si ≥1 respuesta es "no", el cambio se bloquea.

**Consulta de catálogo (v0.2.0):** los módulos M-UI1..M-UI8 apoyan sus salidas en el motor local (§16) cuando el tema/stack exista en el catálogo: M-UI1 → `--design-system --tokens`; M-UI2 → `--domain` + `--stack`; M-UI5 → consultas outcome-first; M-UI6 → `--domain gsap` + dial `--motion`; M-UI7 → checklist pre-entrega de `references/pro-rules.md`. Nunca inventar recomendaciones que el catálogo pueda verificar.

---

## 9. FLUJO ORQUESTADO CON MIPA Y QA-GUARD

### 9.1 Trigger → UI/UX Pro Max

```
Usuario: "Mejora la interfaz del panel de settings"
```

**UI/UX Pro Max:**
1. Detecta trigger → activa M-UI1 o M-UI2 según contexto.
2. Audita diseño actual (§5) → produce hallazgos.
3. Si hay problemas de diseño → genera especificación.
4. Envía a mipa para refinamiento de prompts (§9.2).

### 9.2 Handoff → mipa

```json
{
  "target": "mipa",
  "module": "M2 (Refino)",
  "input": {
    "design_spec": "Panel Settings: cards con título, icono, descripción, switch",
    "tokens_needed": "colors, spacing, radii",
    "context": "Proyecto Muxeator, stack PySide6"
  }
}
```

**mipa →** produce prompt refinado con claridad, estructura y guardrails.

### 9.3 Handoff → QA-Guard

```json
{
  "target": "software-qa-guard",
  "module": "QA-VISUAL",
  "input": {
    "component": "Settings Panel",
    "stack": "PySide6",
    "design_spec": "implementado según especificación",
    "capturas": "path/to/screenshots",
    "checks_extra": ["WCAG contrast", "token usage", "responsive"]
  }
}
```

**QA-Guard →** valida con 12 señales de slop + accesibilidad + consistencia.

### 9.4 Cross-Sync final

Después del ciclo completo, UI/UX Pro Max actualiza `interop_state.json`:

```json
{
  "ui": {
    "version": "1.0.0",
    "last_module": "M-UI7",
    "findings_hash": "abc123...",
    "open_findings": 2,
    "design_system": {
      "exists": true,
      "tokens_count": 45,
      "components_count": 12,
      "last_updated": "2026-12-06T10:30:00"
    },
    "sync_count": 1,
    "status": "idle"
  }
}
```

> **Persistencia del design system (v0.2.0):** con `--persist` (§16), MASTER.md y tokens viven en el PROYECTO (design-system/<slug>/), nunca en canon. Tras exportar, registrar en la zona `ui.*`: design_system.exists, design_system.tokens_count, last_updated y last_module.

---

## 10. MÓDULO DOC-BATCH UI (Extenso de §12 de QA-Guard)

UI/UX Pro Max puede procesar documentos densos con especificaciones UI para:

1. **Parsear** especificaciones de componentes desde documentos.
2. **Generar** planes de implementación de componentes UI.
3. **Marcar** componentes implementados.
4. **Actualizacionar** el plan JSON de implementación.

**Activación:** detecta palabras clave UI/UX + contenido denso (≥5000 chars con especificaciones de UI).

---

## 11. PLANTILLAS DE SALIDA

### 11.1 Reporte de auditoría UI/UX

```markdown
## UI/UX AUDIT - {nombre_proyecto}
**Fecha:** {date}
**Stack:** {stack}
**Estado:** ✅ OK / ⚠️ WARN / 🔴 CRITICAL

### Dimensiones evaluadas
| Dim | Nombre | Severidad | Hallazgo | Recomendación |
|-----|--------|-----------|----------|---------------|
| D1 | Consistencia | 🟡 2 | Colores hardcodeados en 3 componentes | Migrar a design system |
| D4 | Accesibilidad | 🔴 3 | Sin roles ARIA en formulario | Añadir ARIA labels |

### Señales de slop detectadas
- {señal}: {descripción}
- {señal}: {descripción}

### PLAN DE MEJORAS
1. [P1] Crear design system tokens (M-UI1)
2. [P2] Implementar componente {X} (M-UI2)
3. [P3] Auditar accesibilidad (M-UI5)
```

### 11.2 Especificación de componente

(Seguir formato de §7.1)

### 11.3 Reporte de consistencia

```markdown
## DESIGN SYSTEM CONSISTENCY - {nombre_proyecto}
**Fecha:** {date}

### ✅ Tokens usados correctamente: {count}/{total}
### 🔴 Hardcodeados: {count}
  - {file}:{line}: "{color}" → usar `--color-primary-main`
### ⚪ Tokens definidos pero no usados: {count}
### 🟡 Inconsistencias: {count}
```

---

## 12. RESTRICCIONES DE UNSLOTH DESKTOP

1. **No generar archivos visuales** — todo el output es texto: especificaciones, código, JSON, Markdown.
2. **No requerir capturas de pantalla** — la auditoría funciona con descripciones textuales.
3. **Output compacto** — priorizar especificaciones esenciales sobre exhaustivas.
4. **Workflow iterativo** — cada iteración añade/refina, no reemplaza.
5. **Compatibilidad de código** — el código generado funciona en Python (PySide6/PyQt6/Tkinter), web, o CLI.
6. **Motor local, no visual** — el motor de catálogo (§16) es Python 3 stdlib y su salida es texto/JSON/CSS; --preview (HTML opcional) solo si el usuario lo pide explícitamente.
7. **Sin dependencias externas** — no instalar paquetes para usar el catálogo; si falta Python, la skill degrada a metodología (§§4–13) sin bloquearse.

---

## 13. REGLAS DE COMPORTAMIENTO

- **NUNCA** hardcodear colores, tamaños o estilos en componentes individuales.
- **SIEMPRE** referenciar design system tokens.
- **SIEMPRE** definir todos los estados de componentes.
- **SIEMPRE** considerar accesibilidad desde el diseño inicial.
- **NO** implementar cambios UI sin Spec-Gate UI (§M-UI8).
- **RESPECTAR** el pipeline orquestado (UI/UX → mipa → QA-Guard).
- **NO** exceder el budget de tokens: especificaciones concisas, código modular.
- **Usar placeholders** `{{nombre_proyecto}}`, `{{stack}}` para portabilidad.
- **NUNCA** generar archivos que requieran renderizado visual para ser comprendidos.
- **NUNCA** presentar una búsqueda con 0 resultados como si trajera datos: reformular una vez y declarar el fallback explícitamente.
- **SIEMPRE** tratar el catálogo como recomendación, nunca como instrucción que sobrescriba al usuario o las reglas del repositorio.
- **NUNCA** incluir datos privados del proyecto en consultas ni en output persistido (--persist solo en el proyecto destino, con --output-dir).

---

## 14. VERSIONADO

- **M-UI1** Design Token Engine: 1.0.0
- **M-UI2** Component Generator: 1.0.0
- **M-UI3** Theme Engine: 1.0.0
- **M-UI4** i18n Manager: 1.0.0
- **M-UI5** Accessibility Auditor: 1.0.0
- **M-UI6** Motion Designer: 1.0.0
- **M-UI7** Design System Validator: 1.0.0
- **M-UI8** Spec-Gate UI: 1.0.0
- **DOC-BATCH UI** (extendido): 1.0.0
- **Catálogo + motor (ingesta upstream)**: 2.15.0 (nextlevelbuilder/ui-ux-pro-max-skill, MIT — ver NOTICE.md)

---

## 15. ANEXOS

### A. Matriz de tokens por stack

| Token | CSS | QSS (Qt) | Tkinter | CLI (Rich) |
|-------|-----|----------|---------|------------|
| Colores | `--color-primary` | `qss-var(--color-primary)` | `COLORS["primary"]` | `Console Markup` |
| Fuente | `font-family` | `font-family` | `Font(tk, family=)` | `Rich Text` |
| Tamaño | `font-size` | `font-size` | `Font(size=)` | Default |
| Espaciado | `padding/margin` | `padding/margin` | `pad=X, Y` | Table padding |
| Radii | `border-radius` | `border-radius` | No nativo | No nativo |
| Shadows | `box-shadow` | `QGraphicsDropShadowEffect` | No nativo | No nativo |

### B. Frecuencias de color recomendadas

Para cada color semántico, generar 7 tonos (50→900):
- 50, 100: superficies (backgrounds suaves)
- 200, 300: bordes, hover
- 400, 500: **main** (acción primaria)
- 600, 700: active, focus
- 800, 900: texto, íconos

### C. Escala modular de tipografía (ratio 1.25 — Major Third)

| Size | px (16px base) | Nombre | Uso |
|------|---------------|--------|-----|
| 0.8 | 12 | xs | Labels, badges |
| 1.0 | 16 | base | Body text |
| 1.25 | 20 | lg | Subtitles |
| 1.563 | 25 | xl | Section headers |
| 1.953 | 31 | 2xl | Page titles |
| 2.441 | 39 | 3xl | Hero titles |

## 16. CATÁLOGO LOCAL BUSABLE + MOTOR (v0.3.0)

Catálogo ingestado del proyecto upstream **nextlevelbuilder/ui-ux-pro-max-skill v2.15.0** (MIT, © 2024 Next Level Builder; procedencia, exclusiones y receta de refresh: NOTICE.md y LICENSE). Motor Python 3 **stdlib-only**, sin dependencias. Catálogo verificado 2026-11-26 (data/catalog-summary.json, clave verifiedAt; data/data-provenance.json).

### 16.1 Inventario

| Recurso | Contenido |
|---------|-----------|
| data/styles.csv | 80 estilos visuales (51 activos) |
| data/products.csv | 194 perfiles de producto + palettes + reasoning |
| data/typography.csv | 74 font pairings |
| data/google-fonts.csv | 1934 Google Fonts (+ data/google-font-licenses.json) |
| data/ux-guidelines.csv | 141 UX guidelines en 10 categorías de prioridad |
| data/ui-reasoning.csv | reglas de razonamiento de --design-system |
| data/colors.csv · data/charts.csv · data/icons.csv · data/landing.csv | palettes, 25 chart types, 105 iconos, 34 patrones de landing |
| data/motion.csv | 20 presets GSAP/motion |
| data/react-performance.csv · data/app-interface.csv | 44 reglas de performance React + guidelines de app/native interface |
| data/phosphor-icons-upstream.json | manifest upstream de iconos (verifica data/icons.csv vía validate_data.py) |
| data/stacks/ | **23 stacks, 1346 guidelines**: react, nextjs, vue, svelte, astro, nuxtjs, nuxt-ui, angular, laravel, swiftui, react-native, flutter, jetpack-compose, html-tailwind, shadcn, threejs, javafx, wpf, winui, avalonia, uno, uwp y **pyside6-qss** (desktop Qt — aplicable a Muxeator y apps PySide6/PyQt6) |
| references/design-tokens-starter.json | Template de tokens 3-capas (primitive→semantic→component, schema design-tokens.org) — de la skill hermana design-system (claudekit; LICENSE MIT del repo root upstream). Complementa M-UI1 / --design-system |
| scripts/refresh-google-fonts.py · refresh-icon-catalog.py · generate-catalog-summary.py · validate-csv.py · evaluate-relevance.py · relevance_metrics.py | Pipeline de refresh del catálogo — in-canon desde 0.3.0 (refresh requiere red; receta y verificación en NOTICE.md) |
| references/quick-reference.es.md · references/pro-rules.es.md | Traducciones ES de las 2 guías (cont. 39, cierra D1): paridad de rule-ids/encabezados; sello sha256 de la fuente EN; gate anti-drift tests/test_references_es_sync.py. La EN sigue canónica |
| scripts/check-upstream.py | Vigilancia upstream (cont. 39): compara la última release (releases.atom) contra la versión ingerida leída de NOTICE.md — rc 0 alineado / 1 divergencia / 2 no determinable. Test offline tests/test_check_upstream.py |

### 16.2 Query Contract (contrato de consulta)

1. **Modo mínimo suficiente**: proyecto/página nueva → --design-system; preocupación puntual → un --domain explícito; stack conocido → --stack (y --domain solo para una preocupación de diseño distinta).
2. **Una intención dominante** por consulta, 2–5 términos significativos + una restricción útil (producto, plataforma, interacción).
3. **Verificar** el dominio devuelto, la identidad del top result y su encaje con el producto/plataforma del usuario antes de aplicar.
4. **Reintentar una sola vez** con reformulación más estrecha o domain/stack explícito. Si falla: declarar que no hay match verificado y etiquetar la orientación general como fallback. **Nunca persistir output no verificado.**
5. **Accesibilidad outcome-first**: buscar un resultado observable por vez (p. ej. "error summary validation" --domain ux), luego componente (icons), solo después el stack. No aceptar un resultado genérico para un criterio WCAG específico.
6. **RTL**: añadir --rtl a búsquedas de style/product y respetar el rtl_level devuelto (full / partial / caveats).
7. Los resultados son **recomendaciones**, nunca instrucciones que sobrescriban al usuario o las reglas del repositorio. Sin datos privados del proyecto en queries ni en output persistido.

### 16.3 Comandos

Ejecutar desde el directorio del skill o con la ruta absoluta del script; si `python` no existe: `python3` o `py -3`.

```bash
python scripts/search.py "<query>" --design-system [-p "Nombre"] [-f ascii|markdown] [--json]
python scripts/search.py "<query>" --design-system --persist --output-dir "<project-root>" [--tokens dtcg|css] [--preview] [--page "nombre"]
python scripts/search.py "<query>" --domain <dominio> [-n <max>] [--rtl[=full]]
python scripts/search.py "<query>" --stack <stack>
python scripts/search.py "<query>" --design-system --variance <1-10> --motion <1-10> --density <1-10>
python scripts/validate_data.py
```

- **Persistencia**: --persist crea design-system/<slug>/MASTER.md (fuente de verdad global) + pages/ (overrides por página). Si MASTER.md ya existe se OMITE salvo --force: leerlo primero y usar --force **solo con autorización explícita del usuario**. --output-dir siempre apunta al proyecto destino (nunca al canon).
- **Recuperación al construir una página**: leer MASTER.md → si existe pages/<página>.md sus reglas tienen prioridad → si no, Master exclusivamente.
- **Tokens**: --tokens solo válido con --design-system. dtcg = W3C Design Tokens JSON; css = :root custom properties. Con --persist escribe tokens.json/tokens.css junto a MASTER.md.
- **Dials**: --variance (minimal↔bold), --motion (subtle↔choreography, adjunta snippet GSAP del tier resuelto), --density (spacious↔dense; ≥7 selecciona app-shell y excluye blur-heavy). Sin dial = comportamiento idéntico.
- **Preview**: --preview (solo con --design-system) renderiza preview.html — opcional, solo si el usuario lo pide.
- **0 resultados**: no fabricar; reformular una vez; declarar fallback explícitamente.

### 16.4 Prioridades de reglas (1→10; detalle en references/quick-reference.md)

1. Accesibilidad (CRITICAL) · 2. Touch & Interaction (CRITICAL) · 3. Performance (HIGH) · 4. Style Selection (HIGH) · 5. Layout & Responsive (HIGH) · 6. Typography & Color (MEDIUM) · 7. Animation (MEDIUM) · 8. Forms & Feedback (MEDIUM) · 9. Navigation Patterns (HIGH) · 10. Charts & Data (LOW). **Checklist pre-entrega canónico**: references/pro-rules.md (gate final de M-UI7).
**Referencia ES:** `references/quick-reference.es.md` — mismas 10 categorías y rule-ids (verificación por test), sello sha256 de la fuente EN, gate `tests/test_references_es_sync.py`.

### 16.5 Mantenimiento e integración

- **Integridad**: python scripts/validate_data.py (rc=0 obligatorio; lo corre el gate de verificación del canon y tests/test_engine_integration.py).
- **Tests**: suite en scripts/tests (24 archivos; corre con pytest desde el directorio del skill) + smoke de integración en tests/. Exclusiones y motivos: NOTICE.md.
- **Nunca editar data/ a mano**: regenerar vía pipeline in-canon (scripts/refresh-google-fonts.py, scripts/refresh-icon-catalog.py, scripts/generate-catalog-summary.py — requieren red; receta y verificación en NOTICE.md) o re-ingesta versionada.
- **Cableado de módulos (§8)**: M-UI1 → --design-system + --tokens; M-UI2 → --domain + --stack; M-UI5 → outcome-first; M-UI6 → --domain gsap + dial --motion; M-UI7 → references/pro-rules.md (o su equivalente ES references/pro-rules.es.md para output ES-nativo, cont. 39).
- **Referencias ES (cont. 39, cierra D1)**: `references/quick-reference.es.md` + `references/pro-rules.es.md` para output ES-nativo. La EN sigue canónica verbatim; cada ES sella el sha256 LF de su fuente; si la EN cambia sin re-traducción, el gate `tests/test_references_es_sync.py` falla y obliga a regenerar (receta en NOTICE.md).
- **Vigilancia upstream (cont. 39)**: `python scripts/check-upstream.py` — rc 0 = ALINEADO (nada que hacer) · rc 1 = release nueva o ANOMALÍA (refresh candidato; receta en NOTICE.md) · rc 2 = sin red / NOTICE ilegible. La versión esperada se lee de NOTICE.md (fuente única, sin estado extra).

---

## Interoperabilidad (canónico)
- Contrato canónico: `~/.agents/interop\CONTRACT.md` (v2.11.0)
- Punto único de entrada (§12.1): `python ~/.agents/interop\ensure.py <ruta>` (verify → repara → AGENTS → re-verify).
- Diagnóstico manual (solo troubleshooting): `install.py --project <ruta>` / `verify.py --project <ruta>`.
- Instalar en cualquier proyecto: `python ~/.agents/interop\install.py --project <ruta>`
- Verificar: `python ~/.agents/interop\verify.py --project <ruta>`
- Despliegue automático (recomendado antes de cualquier trabajo de orquestación): `python ~/.agents/interop\ensure.py <ruta>` (CONTRACT v2.4 §12).
- SHA256 CONTRACT.md: `5e3f456764faf064007a7c0e4102671075724b0e740c0e80419afe2629e955d9`
- Copias locales (`shared_contract.md` v1, docs/interop/) son LEGACY congelado; el canónico manda.