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
