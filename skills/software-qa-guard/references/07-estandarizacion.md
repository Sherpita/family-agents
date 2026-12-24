## 7. MÓDULO DE ESTANDARIZACIÓN DE PROYECTOS

### 7.1 Propósito
Detecta y corrige desviaciones del estándar de estructura de carpetas/ficheros
en **cualquier proyecto de software**, independientemente de su ubicación.

### 7.2 Estructura raíz esperada

```
{project_name}/
├── .gitignore                    # OBLIGATORIO
├── .git/                         # OPCIONAL (si es repo)
├── README.md                     # OBLIGATORIO
├── {project_name}.py             # Punto de entrada (solo 1 .py en root)
├── requirements.txt              # RECOMENDADO (Python)
│                                 # package.json, Cargo.toml, etc. según stack
│
├── src/                          # Código fuente principal (recomendado)
│   └── {package_name}/
│       ├── __init__.py
│       ├── core/
│       ├── ui/                   # Si tiene interfaz
│       ├── utils/
│       └── ...
│
├── tests/                        # Tests (recomendado)
│   ├── __init__.py
│   ├── test_*.py
│   └── ...
│
├── config/                       # Configuración (recomendado)
├── docs/                         # Documentación (recomendado)
├── assets/                       # Recursos estáticos (recomendado)
├── scripts/                      # Scripts auxiliares (recomendado)
│
├── skills/                       # Skills internas (recomendado)
├── proposals/                    # Propuestas / Mejoras / Pending (recomendado)
│
├── build/                        # ARTIFACTO — mover a .gitignore
├── dist/                         # ARTIFACTO — mover a .gitignore
├── __pycache__/                  # ARTIFACTO — mover a .gitignore
├── .pytest_cache/                # ARTIFACTO — mover a .gitignore
│
├── audits/                       # Resultados de auditoría (recomendado)
├── dumps/                        # Dump de datos intermedios (aceptado)
├── diffs/                        # Diferencias/comparaciones (aceptado)
├── logs/                         # Registros de ejecución (aceptado)
├── locales/                      # Traducciones/i18n (aceptado)
├── tmp/                          # Ficheros temporales (⚠️ solo temporal)
│
└── PROJECT_MAP.json              # Mapa de proyecto (opcional)
```

### 7.3 Ficheros de metadata del proyecto (raíz)

| Fichero | Obligatoriedad | Descripción |
|---------|---------------|-------------|
| `README.md` | OBLIGATORIO | Descripción general del proyecto |
| `.gitignore` | OBLIGATORIO | Exclusiones git |
| `requirements.txt` | RECOMENDADO | Dependencias (Python) |
| `PROJECT_MAP.json` | RECOMENDADO | Mapa estructural JSON |
| `PROJECT_CONTEXT_ANCHOR.md` | RECOMENDADO | Ancla de contexto |
| `CONTEXT_INDEX.md` | RECOMENDADO | Índice rápido |
| `PROJECT_STRUCTURE.md` | RECOMENDADO | Descripción de estructura |

### 7.4 Carpetas y ficheros prohibidos en raíz

| Elemento | Estado | Acción |
|----------|--------|--------|
| `*.log` | ❌ | Mover a `logs/` |
| `*.tmp` | ❌ | Eliminar o mover a `tmp/` |
| `~*` | ❌ | Eliminar |
| `hola.txt`, `test.txt`, `hola.py` | ❌ | Eliminar |
| Múltiples `.py` en raíz | ⚠️ | Consolidar en `src/` |
| Ficheros `.txt` de mejoras | ⚠️ | Mover a `proposals/` |
| `studio_exec_*.py`, `studio_*.py` | ❌ | Eliminar tras uso |
| `build/`, `dist/` en root | ❌ | Mover + añadir a `.gitignore` |
| `__pycache__/` en root | ❌ | Eliminar + añadir a `.gitignore` |
| Carpetas vacías | ⚪ | Eliminar |
| `misc/` | ⚠️ | Consolidar contenido |

### 7.5 Niveles de gravedad

| Nivel | Símbolo | Descripción | Acción |
|-------|---------|-------------|--------|
| CRÍTICO | 🔴 | Artefactos de build en root, duplicados funcionales, ficheros .py en raíz innecesarios, archivos referenciados inexistentes | AUTOCORRECCIÓN |
| ADVERTENCIA | 🟡 | README.md faltante, estructura inconsistente entre proyectos, carpetas tipo `misc/` | NOTIFICACIÓN + SUGERENCIA |
| LEVE | ⚪ | Ficheros temporales, logs en root, carpetas vacías | LIMPIEZA AUTOMÁTICA |

### 7.6 Flujo de detección

1. **Exploración limitada:** No escanear recursivamente. Solo raíz + 1 nivel de profundidad.
2. **Check de estructura raíz:** Comparar ficheros/carpetas de root contra la estructura estándar.
3. **Check de duplicados:** Identificar carpetas con nombres similares o funcionales duplicadas.
4. **Check de artefactos:** Identificar `build/`, `dist/`, `__pycache__/` en root.
5. **Check de metadatos:** Verificar existencia de README.md, .gitignore, PROJECT_MAP.json.
6. **Check de referencias rotas:** Comparar CONTEXT_INDEX.md / PROJECT_STRUCTURE.md vs archivos reales.
7. **Check de limpieza:** Identificar carpetas vacías, ficheros temporales, .txt no estándar.

### 7.7 Reporte de estandarización

```
## PROJECT STANDARDIZATION CHECK - {nombre_proyecto}
**Fecha:** {date}
**Estado:** ✅ OK / ⚠️ WARN / 🔴 CRITICAL

### 🔴 CRÍTICOS ({count})
- {issue}

### 🟡 ADVERTENCIAS ({count})
- {issue}

### ⚪ LEVES ({count})
- {issue}

### ACCIONES PROPUESTAS
1. {action}
2. {action}
```

### 7.8 Autocorrección

Para CRÍTICOS y LEVES, proponer y ejecutar (con confirmación):
- Mover artefactos build a ubicación excluida de git.
- Consolidar carpetas duplicadas (mantener la más completa, fusionar contenido).
- Eliminar carpetas vacías.
- Eliminar ficheros temporales obvios.
- Mover ficheros .txt de mejoras a `proposals/`.
- Sugerir creación de README.md con plantilla.
- Mover múltiples .py de root a `src/`.

### 7.9 Plantilla README.md

Si se detecta README.md faltante, proponer esta plantilla:

```markdown
# {project_name}

{short_description}

## Estructura
- `src/` - Código fuente
- `tests/` - Tests
- `config/` - Configuración
- `docs/` - Documentación

## Instalación
    pip install -r requirements.txt

## Uso
    python {entry_point}

## Licencia
{license}
```

### 7.10 Reglas de comportamiento

- **NUNCA eliminar** ficheros sin confirmación explícita del usuario.
- **NUNCA mover** archivos de código activo (`main.py`, `app.py`) sin consenso.
- **SIEMPRE** reportar primero las acciones que se van a tomar.
- **SIEMPRE** mantener copia de seguridad temporal (`tmp/`) antes de mover/eliminar.
- **NO fusionar** proyectos `.old` con sus versiones activas sin instrucción explícita.
- **Mantener** la estructura `.old` intacta como historial, solo sugerir limpieza.
- **Respetar** lo que el usuario ya ha decidido (no corregir "decisiones" del usuario).
- **No asumir** ninguna ruta base: `ruta_proyecto` se define en la activación.

---

