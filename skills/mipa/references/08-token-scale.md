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
