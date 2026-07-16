# URL Shortener API

[![CI](https://github.com/Franciscoleylim/url-shortener-api/actions/workflows/ci.yml/badge.svg)](https://github.com/Franciscoleylim/url-shortener-api/actions/workflows/ci.yml)

API acortadora de URLs con métricas de uso. Proyecto final de la Capacitación TD (Transformación Digital) de Salud Digna.

Construida con **Python 3.12 · FastAPI · SQLModel · SQLite**, con pipeline de CI/CD en GitHub Actions, revisión de seguridad OWASP y un agente de IA que analiza los issues del repositorio.

## Qué hace

- **Acortar**: `POST /links` recibe una URL larga y devuelve un código corto. Público, con rate limit por IP.
- **Redirigir**: `GET /{code}` redirige al destino (307, sin caché) y registra la visita.
- **Métricas**: `GET /links/{code}/stats` devuelve total de visitas, último acceso y desglose de los últimos 30 días. Requiere API key.
- **Desactivar**: `DELETE /links/{code}` da de baja lógica el link. Requiere API key.

## Cómo correrlo

Requisitos: [uv](https://docs.astral.sh/uv/) (o pip + venv) y Python 3.12.

```bash
git clone https://github.com/Franciscoleylim/url-shortener-api.git
cd url-shortener-api
uv sync
cp .env.example .env   # edita API_KEY con una clave propia
uv run uvicorn app.main:app --reload
```

La documentación interactiva (Swagger) `http://localhost:8000/docs`.

### Ejemplos con curl

```bash
# Acortar una URL
curl -X POST http://localhost:8000/links \
  -H 'Content-Type: application/json' \
  -d '{"target_url": "https://example.com/una/ruta/muy/larga"}'

# Seguir el link corto (307 → destino)
curl -i http://localhost:8000/abc1234

# Consultar métricas (requiere API key)
curl http://localhost:8000/links/abc1234/stats -H 'X-API-Key: tu-clave'

# Desactivar un link (requiere API key)
curl -X DELETE http://localhost:8000/links/abc1234 -H 'X-API-Key: tu-clave'
```

## Calidad local

```bash
uv sync --all-groups
uv run ruff check . && uv run ruff format --check .   # lint y formato
uv run pytest                                          # tests + cobertura mínima 80%
uv run bandit -r app agent -ll                         # análisis estático de seguridad
uv run pip-audit                                       # vulnerabilidades en dependencias
```

El pipeline de CI (`.github/workflows/ci.yml`) corre estos mismos checks en cuatro jobs (`lint`, `test`, `security`, `smoke`) en cada push y pull request.

## Documentación

| Documento | Contenido |
|---|---|
| [`docs/ARQUITECTURA.md`](docs/ARQUITECTURA.md) | Capas, flujo del redirect y esquema de datos |
| [`docs/OWASP.md`](docs/OWASP.md) | Revisión de seguridad por riesgo OWASP + limitaciones conocidas |
| [`docs/AGENTE.md`](docs/AGENTE.md) | El agente que analiza issues: qué hace, sus prompts, sus límites y ejemplos reales |

## Agente de issues

Al abrir un issue, un workflow (`.github/workflows/issue-agent.yml`) lo analiza con IA y publica un comentario con clasificación, archivos afectados, plan propuesto y un test de pytest concreto. El agente **solo comenta**: no tiene permisos de escritura sobre el código, y todos sus comentarios se identifican como generados por IA.

