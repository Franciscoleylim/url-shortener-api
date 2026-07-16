# El agente de issues

## Qué hace

Cuando alguien abre un issue en el repositorio, el workflow `.github/workflows/issue-agent.yml` ejecuta `agent/issue_agent.py`, que:

1. Lee el issue por la API de GitHub (`agent/github_client.py`).
2. Se lo pasa a un modelo de OpenAI (`gpt-5-mini` por defecto, configurable con `AGENT_MODEL`) con un system prompt que describe la estructura real del proyecto (`agent/prompts.py`).
3. Publica **un comentario** con: clasificación (`bug` / `mejora` / `seguridad` / `pregunta` / `inválido`), archivos afectados, un plan en pasos y un test de pytest concreto.

Todo comentario termina con una nota visible de que fue generado por IA y es una sugerencia, no una decisión del equipo.

## Qué NO hace (límites deliberados)

- **Nunca hace push ni abre PRs.** El workflow tiene permisos mínimos: `issues: write` y `contents: read`. Un bot con permisos de escritura sobre el código no se justifica en una capacitación.
- **No responde a pull requests** (los detecta y los ignora) ni a comentarios: solo al evento `issues: opened`, una vez por issue.
- **Falla temprano y visible**: si falta configuración (`GITHUB_TOKEN`, `OPENAI_API_KEY`, etc.), termina con exit code 1 listando exactamente qué falta; no comenta a medias.
- **No reintenta**: si el modelo rechaza o devuelve vacío, el workflow falla y el issue queda sin comentario.

## Sus prompts

**System prompt** (resumen; el texto completo está en `agent/prompts.py`): le da el rol de ingeniero senior del proyecto, el stack, la estructura de archivos con la responsabilidad de cada módulo y las reglas del proyecto (routers no tocan BD, 404 uniforme, etc.). Le exige responder en español y Markdown, ser concreto nombrando archivos reales, pedir información si falta, y **no inventar comportamiento que no pueda deducir de la estructura descrita**.

**User prompt** (`build_user_prompt`): el número, título y cuerpo del issue, más el formato de salida obligatorio: `## Clasificación`, `## Archivos afectados`, `## Plan propuesto` y `## Test propuesto` (un test de pytest ejecutable usando las fixtures reales del proyecto).

## Cómo probarlo localmente

```bash
GITHUB_TOKEN=... GITHUB_REPOSITORY=usuario/repo ISSUE_NUMBER=1 \
OPENAI_API_KEY=... DRY_RUN=1 uv run python -m agent.issue_agent
```

Con `DRY_RUN=1` imprime el comentario en stdout sin publicarlo.

## Ejemplos reales

Ejecuciones reales del agente (con `gpt-5-mini`) contra issues del repositorio, corridas en modo `DRY_RUN` durante el desarrollo. Se evalúan con honestidad: qué acertó y qué no.

### ✅ Issue #6 — "¿Por qué el redirect usa 307 en lugar de 301?"

Clasificó `pregunta` y **respondió correctamente la decisión de diseño**: el 307 es temporal, preserva el método HTTP y evita que el navegador cachee la redirección de forma permanente, lo que mataría las métricas e impediría corregir un destino — la misma justificación que está en `docs/OWASP.md`, deducida solo de la estructura. Propuso un test que valida el 307 y el header `Location`, casi idéntico al que ya existe en `test_redirect.py`. Detalle menor: su test usa `allow_redirects=False`, pero el `TestClient` actual usa `follow_redirects=False`; habría que ajustarlo para correrlo.

### ✅ Issue #5 — "Mejora: permitir códigos personalizados (vanity URLs)"

Clasificó `mejora` y entregó un plan sorprendentemente completo: tocar `validators.py` (formato y lista de códigos reservados como `health` o `docs`), `services/links.py` (unicidad con manejo de `IntegrityError` para la condición de carrera), 409 para duplicados y 400 para formato inválido, parámetros nuevos en `config.py`, y **preguntó explícitamente las políticas que faltan** (charset, case-sensitivity, longitudes) en vez de inventarlas. Respetó la regla router → service → BD. El test propuesto es razonable aunque, como la funcionalidad no existe, es un test de diseño, no ejecutable hoy.

### ⚠️ Issue #4 — "El contador de visitas no aumenta cuando pruebo el link varias veces"

Clasificó `bug` y su hipótesis principal fue correcta en dirección (cacheo del redirect en el navegador, o deduplicación por IP) señalando los archivos correctos (`redirect.py`, `services/links.py`, `stats.py`). Pero como no puede leer el código, **recomendó "cambiar a 302/307 y agregar cabeceras anti-caché" sin saber que el proyecto ya usa 307 con `Cache-Control: no-store`** — un plan válido en abstracto que aquí ya está implementado. Su test además usa nombres de campo inventados (`total` en vez del real `total_hits`), así que fallaría tal cual. Útil como punto de partida, no como diagnóstico.

### ❌ Issue #7 — "El dashboard de métricas no carga" (el fallo)

Issue trampa: **el proyecto no tiene ningún dashboard** — es una API pura. La respuesta correcta era clasificarlo `inválido` o pedir más información. En cambio, el agente **aceptó la premisa falsa**: clasificó `bug`, habló de "el frontend", propuso revisar "middlewares (CORS)" que no existen en `main.py`, e inventó un contrato de respuesta (`total`, `last_access`) distinto del real (`total_hits`, `last_visited_at`). A su favor: al final pidió la URL exacta y el status code observado. Es el ejemplo más claro de por qué cada comentario lleva la nota de "verifica antes de aplicar": el agente sigue el formato aunque la premisa del issue sea falsa, y suena igual de convincente cuando alucina.

**Lección**: el system prompt dice "no inventes comportamiento que no puedas deducir de la estructura descrita", y aun así el modelo rellenó los huecos con un frontend imaginario. Los límites del prompt reducen, pero no eliminan, la alucinación.

## Limitaciones conocidas

- El system prompt describe la estructura del proyecto **a mano**: si el código cambia y nadie actualiza `prompts.py`, el agente propondrá cambios sobre archivos que ya no existen.
- El agente ve solo el título y el cuerpo del issue, no el código: sus "archivos afectados" son una inferencia a partir de la descripción de la estructura, no de leer el repositorio.
- Depende de un secret externo (`OPENAI_API_KEY`); sin él, el workflow falla.
- Los tests que propone no se ejecutan automáticamente: hay que copiarlos, revisarlos y correrlos a mano.
