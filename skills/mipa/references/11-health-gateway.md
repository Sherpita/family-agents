## HEALTH GATEWAY — Diagnóstico y Verificación (Nuevo en v2.2.0)

El Health Gateway es un sistema de diagnóstico que verifica la integridad estructural
y operativa de mipa antes y después de cualquier cambio.

### /health — Diagnóstico estructural
**Trigger:** `/health`
**Uso:** Verificar integridad de la skill sin modificar nada.

Protocolo:
1. Ejecutar `fenceBalance()` sobre el cuerpo completo de SKILL_mipa.md.
2. Contar módulos activos (`### M{N}`) y verificar que la cuenta sea 28.
3. Verificar que no haya versiones obsoletas referenciadas (v2.0.x en body).
4. Verificar integridad de cross-skill refs (M23↔RSC25, M24↔RSC27, M25↔RSC29, M26↔RSC30, M27↔RSC31, M28↔RSC28).
5. Generar reporte: `[MIPA-HEALTH] balanced={bool} modules={count} cross_refs={count}/6 issues={list}`.
6. Si `balanced==false` o `modules≠28` → rechazar cambios pendientes, sugerir fix.
7. Si `cross_refs<6` → verificar qué espejos están rotos.

### /status — Verificación cross-skill
**Trigger:** `/status`
**Uso:** Verificar que los pares espejo mipa ↔ software-qa-guard estén sincronizados.

Protocolo:
1. Para cada par espejo (M23↔RSC25, M24↔RSC27, M25↔RSC29, M26↔RSC30, M27↔RSC31, M28↔RSC28):
   a. Verificar que ambos módulos existen.
   b. Verificar que los thresholds/señales coincidan.
   c. Generar señal: `synced | drifted | missing`.
2. Publicar `qa.open_findings` con tipo `health_check`.
3. Si algún par está `drifted` → generar recomendación de sincronización.
4. Si algún par está `missing` → alertar de que falta el espejo.
5. Reporte final: `status_report: total_pairs=6 synced=X drifted=Y missing=Z`.

### Señales del Health Gateway
| Señal | Umbral | Reacción |
|-------|--------|----------|
| `balanced` | false | Bloqueo — delimitadores desbalanceados |
| `modules_count` | ≠28 | Alerta — módulos faltantes o extraños |
| `cross_ref_integrity` | <6 | Alerta — espejos rotos |
| `version_drift` | presente en body | Advertencia — versiones obsoletas |
| `threshold_mismatch` | entre pares espejo | Alerta — desincronización cross-skill |
