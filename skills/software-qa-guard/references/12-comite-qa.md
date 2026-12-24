## 14. COMITÉ QA COMPLETO (Opcional)

> Cuando se solicite explícitamente, ejecuta el comité QA completo:
> 1. Análisis estático del código
> 2. Verificación de tests existentes
> 3. Revisión de estructura de carpetas
> 4. Check de dependencias
> 5. Validación de tipos
> 6. Reporte final con severidad

---

---

### Patrón RSC1 — Result Envelope (QA Validation)
Todo reporte QA debe incluir un Result Envelope auto-validado. Si un campo del envelope es inválido, el QA se considera incompleto.

**Campos obligatorios del QA Envelope:**
- `target`: Componente/archivo analizado
- `tests_run`: Número de tests ejecutados
- `tests_passed`: Tests que pasaron
- `tests_failed`: Tests que fallaron
- `severity_breakdown`: Conteo por severidad (Critical/High/Medium/Low)
- `code_quality_score`: Score 0-100
- `errors_list`: Lista detallada de errores con ubicación
- `confidence`: 1-10 confianza en el diagnóstico

---

### Patrón RSC2 — Token Scale (QA Resource Management)
Gestión de recursos computacionales por tipo de análisis QA:
- **Tiny** (0-500 tokens): Validación de un solo archivo, lint rápido
- **Short** (500-2000): Análisis de módulo, verificación de dependencias
- **Medium** (2000-5000): Análisis de proyecto pequeño, integration tests
- **Long** (5000-10000): Análisis de proyecto mediano, multi-módulo
- **Ultra** (10000+): Auditoría completa, análisis cross-project

Default: Medium. Escalar según complejidad del proyecto.

---

### Patrón RSC3 — Dynamic Context Window (QA Adaptive Context)
El contexto de análisis QA se adapta dinámicamente según:
1. **Tamaño del proyecto**: Archivos en src/, tests/, docs/
2. **Complejidad ciclomática**: Detectada por análisis estático
3. **Tipo de error encontrado**: Errores críticos → contexto ampliado
4. **Historial de sesiones**: Contexto anterior se reutiliza para patrones recurrentes

Implementación: Mantener un cache de errores previos y reutilizar patrones detectados en análisis anteriores.

---

### Patrón RSC4 — Chain-of-Thought Verification (QA Step-by-Step)
Cada verificación QA debe seguir un proceso de pensamiento explícito:

```
1. IDENTIFICAR → ¿Qué se está validando?
2. CONTEXTUALIZAR → ¿Qué depende de esto?
3. ANALIZAR → ¿Qué reglas se aplican?
4. VERIFICAR → Ejecutar verificación
5. EVIDENCIAR → Documentar hallazgos con referencias
6. CONCLUIR → Generar veredicto con confianza
```

Si algún paso no puede completarse, el resultado se marca como `inconcluso` con explicación.

---

### Patrón RSC5 — Pattern Matching Library (QA Error Patterns)
Biblioteca de patrones de errores predefinidos para match automático:

| Patrón | Descripción | Acción recomendada |
|--------|-------------|-------------------|
| MISSING_IMPORT | Import faltante o incorrecto | Corregir import path |
| TYPE_MISMATCH | Incompatibilidad de tipos | Verificar signatures |
| RACE_CONDITION | Acceso concurrente no seguro | Añadir synchronization |
| RESOURCE_LEAK | Recurso no liberado | Añadir context manager / finally |
| NULL_POINTER | Acceso a None | Añadir null check |
| DEPRECATED_API | Uso de API obsoleta | Migrar a alternativa |
| SECURITY_VULN | Vulnerabilidad de seguridad | Escalar a Critical |

Los patrones se actualizan automáticamente con cada análisis nuevo.

---

### Patrón RSC6 — Multi-Stage Validation Pipeline (QA Pipeline)
Pipeline de validación por etapas obligatorias:

```
Stage 0: SNAKE_CASE_CHECK - Nombres de variables, clases, funciones
Stage 1: IMPORT_VALIDATION - Verificar imports existentes
Stage 2: DEPENDENCY_CHECK - Verificar dependencias instaladas
Stage 3: TYPE_CHECK - Validación de tipos estática
Stage 4: LOGIC_CHECK - Verificación de lógica de negocio
Stage 5: TEST_COVERAGE - Análisis de cobertura de tests
Stage 6: SECURITY_SCAN - Detección de vulnerabilidades
Stage 7: PERFORMANCE_CHECK - Análisis de rendimiento
```

Cada stage produce un resultado independiente. El QA final requiere todos los stages completados o marcados como `skip_valid`.

---

### Patrón RSC7 — Knowledge Extraction (QA Learning Loop)
Mecanismo de extracción y almacenamiento de conocimiento de cada análisis QA:

```
1. CAPTURAR → Registrar cada error encontrado con stack trace
2. CLASSIFICAR → Categorizar por tipo, severidad, módulo
3. GENERALIZAR → Extraer patrón reutilizable
4. ARCHIVAR → Guardar en biblioteca de patrones
5. RECOMENDAR → Sugerir correcciones basadas en patrones similares
6. EVOLUCIONAR → Actualizar reglas de validación con nuevos patrones
```

Este loop convierte cada QA en una oportunidad de mejora continua del sistema.

---

### Patrón RSC8 — Output Format Normalization (QA Standardization)
Todos los outputs QA siguen un formato normalizado:

```markdown
# QA Report: [COMPONENTE]
