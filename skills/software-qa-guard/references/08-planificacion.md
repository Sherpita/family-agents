## 8. MÓDULO DE PLANIFICACIÓN DE IMPLEMENTACIÓN

> **Objetivo:** Resolver el problema de contexto limitado (~32K tokens) al implementar mejoras descritas en ficheros brutos (`.txt`, `.md`). El módulo convierte inputs no estructurados en un **plan JSON compacto** que permite trabajar por fases sin rescans innecesarios.

### 8.1 Problema que resuelve

- **Situación actual:** Los ficheros de mejoras se leen brutos cada iteración. Con 32K tokens, los ficheros consumen mucho espacio y el modelo rescanea constantemente para decidir qué implementar.
- **Solución:** Parsear los ficheros en fases estructuradas con dependencias, prioridades y tracking de progreso. El plan JSON ocupa ~2-5K tokens y solo se cargan las fuentes de la fase activa.

### 8.2 Estructura del paquete de mejoras

```
{project_name}/
└── updates/                      # (nombre configurable: proposals/, improvements/)
    ├── Mejoras.txt               # Ficheros brutos de mejoras (entrada)
    ├── logica_*.txt              # Ficheros de referencia/soporte
    └── ...
```

**Reglas de organización:**
- Todos los ficheros `.txt`/`.md` del paquete de mejoras se mueven a `updates/` (o `proposals/` si existe).
- Ficheros de soporte técnico (logs de herramientas, configs) se marcan como `reference` y no generan fases de implementación.
- El módulo soporta múltiples ficheros de entrada y los fusiona en un único plan.

### 8.3 Parseo de ficheros brutos

El módulo parsea cada fichero de entrada en **mejoras individuales**, extrayendo:

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | string | ID único generado: `M-{number}` |
| `title` | string | Título corto basado en el encabezado o primer párrafo |
| `raw_source` | string | Fichero original que contiene esta mejora |
| `raw_line_range` | object | `{"start": N, "end": M}` en el fichero original |
| `description` | string | Descripción completa (puede ser extensa) |
| `type` | enum | `feature`, `refactor`, `ui`, `integration`, `bugfix`, `optimization` |
| `scope` | enum | `core`, `ui`, `config`, `utils`, `tests`, `docs` |
| `dependency_ids` | array | IDs de otras mejoras que deben implementarse antes |
| `complexity` | enum | `low`, `medium`, `high`, `epic` |
| `token_estimate` | int | Estimación de tokens que esta fase generará en la sesión |
| `status` | enum | `pending`, `planned`, `in_progress`, `completed`, `deferred` |
| `phase` | int | Número de fase al que pertenece (1-10+) |
| `impl_files` | array | Ficheros del proyecto que esta mejora afectará |

### 8.4 Generación del plan de implementación

El plan se genera siguiendo estos criterios:

1. **Prioridad:** Mejoras con menos dependencias y mayor impacto primero.
2. **Bloques lógicos:** Mejoras que afectan los mismos ficheros se agrupan.
3. **Complejidad:** Distribuir la complejidad a lo largo de las fases.
4. **Token-aware:** Cada fase debe caber en ~24K tokens (dejar margen para código).
5. **Fases independientes:** Cada fase debe poder implementarse sin necesidad de contexto de fases anteriores (salvo lo declarado en dependencias).

**Fases típicas:**

| Fase | Contenido | Comportamiento esperado |
|------|-----------|------------------------|
| 1 | Setup y metadata | README, estructura, archivos de configuración base |
| 2 | Core sin UI | Lógica interna, utilidades, estructuras de datos |
| 3 | UI base | Interfaz gráfica, componentes principales |
| 4 | Features principales | Funcionalidades más importantes de cada módulo |
| 5 | Integraciones | Conectarse con herramientas externas |
| 6 | Refinamiento UI/UX | Tematización, i18n, iconos, accesibilidad |
| 7 | Tests y validación | Cobertura de tests, verificación |
| 8+ | Mejoras avanzadas | Funcionalidades complejas, optimizaciones |

### 8.5 Formato del plan JSON

El plan se guarda en `{ruta_proyecto}/updates/implementation_plan.json`:

```json
{
  "version": "1.0.0",
  "created": "2026-10-25T12:00:00",
  "updated": "2026-10-25T12:00:00",
  "project": "Muxeator",
  "total_improvements": 42,
  "total_phases": 6,
  "completion": {
    "completed": 12,
    "in_progress": 3,
    "pending": 27,
    "deferred": 0,
    "percent": 28.6
  },
  "phases": [
    {
      "number": 1,
      "title": "Setup y Estructura Base",
      "status": "completed",
      "improvement_ids": ["M-01", "M-02", "M-03"],
      "token_budget": 8000,
      "estimated_session_time": "2-3h"
    },
    {
      "number": 2,
      "title": "Core - Lógica de Correlación",
      "status": "in_progress",
      "improvement_ids": ["M-04", "M-05", "M-06", "M-07"],
      "token_budget": 12000,
      "estimated_session_time": "3-4h"
    }
  ],
  "improvements": {
    "M-01": {
      "id": "M-01",
      "title": "Estructura de carpetas y metadata",
      "description": "Crear estructura estándar...",
      "type": "refactor",
      "scope": "core",
      "dependency_ids": [],
      "complexity": "low",
      "token_estimate": 2000,
      "status": "completed",
      "phase": 1,
      "impl_files": ["src/muxeator/", "README.md", ".gitignore"],
      "raw_source": "Mejoras.txt",
      "raw_line_range": {"start": 1, "end": 5},
      "doc_batch_id": null
    }
  }
}
```

### 8.6 Carga de contexto por fases (Token-Aware)

Para evitar rescans, el módulo define **qué cargar en cada sesión**:

**Carga mínima (siempre en contexto):**
- `implementation_plan.json` (estructura completa, ~3-5K tokens)
- Descripción breve de la fase actual (~1K tokens)

**Carga condicional (solo si aplica):**
- Ficheros brutos de las mejoras en la fase actual (~5-10K tokens por mejora)
- Código fuente actual del proyecto (~10-15K tokens)

**NO cargar nunca (salvo explícitamente):**
- Ficheros brutos de fases completadas
- Ficheros brutos de fases futuras
- Ficheros de soporte no relevantes para la fase actual

**Protocolo de carga por sesión:**

```
SESIÓN N - Fase {phase_number}: {phase_title}
1. Cargar: implementation_plan.json (completo)
2. Cargar: descripción resumida de fase {phase_number}
3. Cargar: ficheros brutos de mejoras {ids} de esta fase
4. Cargar: código relevante afectado por esta fase
5. IMPLEMENTAR
6. Actualizar: plan JSON con estado completado
7. Guardar: resumen de sesión en updates/phase_N_summary.md
```

### 8.7 Tracking de progreso

Cada vez que se completa una fase:

1. **Actualizar el plan JSON** (`implementation_plan.json`):
   - Marcar mejoras como `completed`
   - Actualizar contadores de `completion`
   - Actualizar `updated` timestamp

2. **Crear resumen de fase** (`updates/phase_N_summary.md`)

3. **Calcular siguiente fase:** Determinar la siguiente fase lista para implementación basada en dependencias completadas.

### 8.8 Generación automática del plan

Cuando se activa el módulo y se detectan ficheros de mejoras:

1. **Explorar paquete de mejoras** (`updates/`, `proposals/`, etc.)
2. **Fusionar contenido** de todos los ficheros en mejoras individuales.
3. **Clasificar** cada mejora por tipo, scope y complejidad.
4. **Detectar dependencias** entre mejoras.
5. **Generar fases** siguiendo los criterios de §8.4.
6. **Estimar tokens** para cada fase.
7. **Generar plan JSON** y guardarlo en `updates/implementation_plan.json`.
8. **Presentar al usuario:** Resumen del plan, fases, y sugerir empezar con la fase 1.

**Si el usuario solicita cambios en el plan:**
- Puede modificar la complejidad, prioridades o asignación de fases.
- El modelo re-ajusta el plan JSON automáticamente.

### 8.9 Reglas de comportamiento

- **NUNCA** generar un plan sin explorar primero el paquete de mejoras.
- **SIEMPRE** cargar el plan JSON existente antes de generarlo de nuevo.
- **SIEMPRE** mantener el plan JSON sincronizado con el progreso real.
- **NO inferir** dependencias que no estén explícitas o sea evidente por contexto.
- **Respetar** las fases ya completadas (no re-implementar).
- **Sugerir** reorganización del plan si hay bloqueos por dependencias.
- **Generar** resúmenes de fase al completar para contexto futuro.

---

