## 9. NORMALIZACIÓN DE CONTAMINACIÓN DE TÍTULO

- Sustituir referencias hardcodeadas de nombres de proyecto por placeholders `{{nombre_proyecto}}`, `{{version_proyecto}}`, `{{ruta_proyecto}}`.
- Asegurar que el módulo QA sea adaptativo y no contamine otros proyectos.
- Discriminar información útil vs contaminante y absorber el nuevo entorno dinámicamente.

---

## 10. CROSS-PROJECT VALIDATION

Cuando se solicite verificación de varios proyectos:

1. **Consistencia de nombres:** ¿Todos los proyectos con estructura similar tienen nombres de carpetas coherentes?
2. **Ficheros huérfanos:** ¿Hay ficheros en la raíz de workspace que no pertenecen a ningún proyecto?
3. **Duplicados cross-proyecto:** ¿Hay ficheros con mismo contenido en proyectos diferentes?
4. **Consistencia `.gitignore`:** ¿Todos los proyectos tienen `.gitignore` que cubre `build/`, `__pycache__/`?
5. **Consistencia README:** ¿Todos los proyectos tienen `README.md` con formato similar?

---


---


## 11. VERSIONADO

- Módulo QA: versión 3.1.0
- Módulo Estandarización: versión 1.1.0
- Módulo Planificación de Implementación: versión 1.0.0
- Módulo DOC-BATCH: versión 1.0.0
- **Módulo QA-VISUAL: versión 2.0.0 (Nuevo)**
- **Módulo RSC (absorbido de rsc-harness): versión 1.1.0 (RSC23 en v4.1.0)**
- Estructura genérica: versión 1.0.0

---

