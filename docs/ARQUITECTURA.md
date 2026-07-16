# Arquitectura

## Capas

La regla central: **los routers no tocan la base de datos**. Todo acceso a datos pasa por la capa de servicios.

```mermaid
flowchart LR
    C[Cliente] --> R[Routers<br/>app/routers/]
    R --> S[Services<br/>app/services/]
    S --> D[(SQLite<br/>SQLModel)]
    R -.dependencias.-> SEC[security.py<br/>rate_limit.py]
    S --> V[validators.py<br/>shortcode.py]
```

- **Routers** (`app/routers/`): traducen HTTP ↔ dominio. Validan entrada con esquemas Pydantic, convierten `None`/`ValueError` de los servicios en 404/400, y declaran seguridad como dependencias de FastAPI (`require_api_key`, `enforce_rate_limit`).
- **Services** (`app/services/`): la lógica. `links.py` crea, busca, desactiva y registra hits; `stats.py` agrega métricas. Reciben la `Session` y `Settings` como parámetros — no conocen HTTP.
- **Módulos de soporte**: `validators.py` (única puerta de entrada de URLs al sistema), `shortcode.py` (generación de códigos, aislado de la BD mediante un callable), `security.py` y `rate_limit.py` (dependencias transversales), `config.py` (settings desde env, cacheadas e inyectables), `database.py` (engine, sesión, init).

## Flujo de una redirección

```mermaid
sequenceDiagram
    participant V as Visitante
    participant R as redirect.py
    participant L as services/links.py
    participant DB as SQLite
    V->>R: GET /{code}
    R->>L: get_active_link(code)
    L->>DB: SELECT link WHERE code
    alt inexistente / expirado / desactivado
        L-->>R: None
        R-->>V: 404 (idéntico en los tres casos)
    else activo
        L->>DB: INSERT hit
        R-->>V: 307 + Cache-Control: no-store
    end
```

## Decisiones estructurales

- **El router de redirect se registra al final** en `main.py`: su ruta comodín `GET /{code}` se tragaría `/health` y `/links` si se registrara antes.
- **`get_active_link` colapsa los tres casos negativos a `None`**: la indistinguibilidad del 404 se garantiza en la capa de servicio, no en cada router.
- **Los tres estados negativos son datos, no borrados**: la baja es lógica (`is_active = False`), así que las métricas históricas de un link desactivado se conservan.
- **Settings inyectables**: `get_settings()` es una dependencia de FastAPI cacheada con `@lru_cache`; los tests la sobreescriben con `dependency_overrides` sin tocar variables de entorno.
- **Stats agrupa en Python**, no con funciones de fecha del motor: el desglose por día itera las filas del rango en memoria, lo que mantiene el código portable a Postgres sin reescribir queries.

## Esquema de datos

```mermaid
erDiagram
    LINK ||--o{ HIT : registra
    LINK {
        int id PK
        string code UK "indexado"
        string target_url
        datetime created_at
        datetime expires_at "nullable"
        bool is_active
        string owner_ip "IP de quien crea, no del visitante"
    }
    HIT {
        int id PK
        int link_id FK "indexado"
        datetime visited_at
        string referer "nullable, max 255"
        string user_agent "nullable, max 255"
    }
```
