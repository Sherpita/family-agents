---
name: buscatron-research
version: 0.2.10
description: 'Asistente de deep research y gestión de conocimiento con Buscatron:
  búsqueda multi-fuente, síntesis citable y exportación a proyectos. Incluye el despliegue
  del servidor MCP de Buscatron (FastMCP: stdio y HTTP con token) para Unsloth Studio.'
---
<!-- interop-bootstrap v1 -->
<!-- Gestionado por el kit interop (CONTRACT v2.4 §17). Inyectado/reparado por
     ensure.py --apply-hooks; sobrevive a ediciones de SKILL.md; si se borra, se repara.
     Kit: ~/.agents/interop -->

- Al usar esta skill en un proyecto con kit interop: comprueba el contexto con
  `ensure.py <ruta-del-proyecto>` (o `skill_pointers.py report <ruta>`).
- El estado canon vive en `skill_state/` del proyecto; no reinventar ni duplicar.

## Buscatron Research Skill

Esta skill permite a Unsloth Desktop actuar como asistente de investigación profunda conectado al ecosistema Buscatron.

### Cuando usarla
Cuando el usuario solicite investigar un tema, sintetizar múltiples fuentes, crear glosarios, notas o documentos con citas trazables. También cuando quiera exponer las herramientas de Buscatron a Unsloth Studio (servidor MCP / launcher).

### Flujo
1. **Planificación**: Identifica objetivo, idiomas objetivo y fuentes de confianza.
2. **Búsqueda multi-fuente**: Usa herramientas web (DuckDuckGo, Wikipedia, Reddit, GitHub) para obtener documentos relevantes.
3. **Extracción y normalización**: Guarda fuentes con metadatos, fecha de extracción y score de confianza.
4. **Síntesis**: Resume hallazgos por fuente y genera síntesis cruzada con citas.
5. **Gestión de conocimiento**: Crea notas, entidades y enlaces en el proyecto Buscatron.
6. **Output**: Proporciona documento markdown con bibliografía, glosario y mapas conceptuales.

### Restricciones
- Siempre cita fuente y URL.
- No inventar datos.
- Respetar derechos y licencias FOSS.
- Multilingüe: español España, catalán, inglés, ruso.

### Completado
Entrega resumen ejecutivo, lista de fuentes verificadas y archivo proyecto listo para importar en Buscatron.

## Despliegue del servidor MCP (Buscatron v0.3.x)

El servidor se ensambla con `buscatron.mcp.server.create_server()`:

- **29 tools** `buscatron_*` (28 handlers + alias `link_entity`): búsqueda
  multi-fuente, síntesis, notas, entidades y grafo, exportación, y gestión de
  proyectos/fuentes/notas/iteraciones.
- **3 recursos**: `buscatron://projects/{project_id}`,
  `buscatron://notes/{note_id}`, `buscatron://sources/{source_id}`.
- **Prompt** «investiga» (tema + idioma; informe con glosario y citas).
- **Auditoría**: `AuditMiddleware` registra cada llamada a tool en
  `logs/audit_buscatron.jsonl` (ambos transportes).

El launcher canónico vive en el proyecto: sandbox/mcp_bat/buscatron_mcp.py
(wrapper Windows: `start_buscatron_mcp.bat`). No duplicar el código del
servidor aquí: el proyecto es la fuente de verdad (evitar deriva).

### Transporte stdio (LocalStdioMCPProvider de Unsloth Studio)

```yaml
providers:
  - name: buscatron-research
    provider_type: stdio
    command: python
    args:
      - sandbox\mcp_bat\buscatron_mcp.py
    env:
      PYTHONPATH: "%CD%\sandbox"
```

Sin auth por diseño: stdio es local, sin red. La auditoría JSONL sí aplica.

### Transporte HTTP (token + rate limit)

```
python sandbox\mcp_bat\buscatron_mcp.py --http [--host 127.0.0.1] [--port 8765]
```

Sirve el servidor streamable en `http://<host>:<port>/mcp` con la seguridad
de la spec del proyecto (buscatron/mcp/security.py):

- **Token Bearer**: `--token` > env `BUSCATRON_MCP_TOKEN` > generado al
  arrancar (se imprime en stderr; no se persiste). 401 si falta o es erróneo.
- **Rate limit** por cliente: env `BUSCATRON_MCP_RATE_LIMIT_PER_MINUTE`
  (default 60/min) → 429 + `Retry-After`.

### Testing

- stdio: reiniciar Unsloth Studio y comprobar que el servidor "Buscatron"
  aparece con sus tools en el panel.
- HTTP: cubierto por los tests del proyecto (tests/unit/test_mcp/,
  incluida la suite de seguridad de token/rate limit).

Nota: `python -m buscatron [--headless]` arranca la API REST + GUI del
producto (puerto 8765), no el servidor MCP. Spec completa:
docs/spec_mcp_buscatron.md del proyecto.

## Seguridad: CVEs → security-audit (CONTRACT §19)

El dominio «CVEs/incidentes del stack» tiene dueño único aquí (buscatron-research):
alimenta la **Fase 0 de security-audit** — búsqueda «<stack>/<dependencia> CVE
advisory» + incidentes relevantes antes de lanzar cazadores. Al entregar resultados
para una auditoría, incluye citas por fuente para que el ledger de cobertura y las
clases de caza de security-audit tracen cada CVE usado. security-audit es el dueño
del dominio de seguridad de apps: buscatron no audita ni triajea, solo aporta fuentes.

## Interoperabilidad (canónico)
- Contrato canónico: `~/.agents/interop\CONTRACT.md` (v2.11.0)
- Punto único de entrada (§12.1): `python ~/.agents/interop\ensure.py <ruta>` (verify → repara → AGENTS → re-verify).
- Diagnóstico manual (solo troubleshooting): `install.py --project <ruta>` / `verify.py --project <ruta>`.
- Instalar en cualquier proyecto: `python ~/.agents/interop\install.py --project <ruta>`
- Verificar: `python ~/.agents/interop\verify.py --project <ruta>`
- Despliegue automático (recomendado antes de cualquier trabajo de orquestación): `python ~/.agents/interop\ensure.py <ruta>` (CONTRACT v2.4 §12).
- SHA256 CONTRACT.md: `5e3f456764faf064007a7c0e4102671075724b0e740c0e80419afe2629e955d9`
- Copias locales (`shared_contract.md` v1, docs/interop/) son LEGACY congelado; el canónico manda.