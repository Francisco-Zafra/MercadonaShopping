# Plan Ajustado: MiApp Compra v2

## Cambios respecto al plan original

| Área | Problema original | Solución aplicada |
|---|---|---|
| Búsqueda | Descarga bajo demanda, lenta | Índice FTS en SQLite, pre-cargado en background |
| Caché | Sin TTL definido | TTL explícito: 6h categorías, 1h productos |
| Base de datos | SQLite en Railway (volátil) | PostgreSQL desde el principio |
| Alexa | SearchProductIntent innecesario en v1 | Eliminado, AddProduct ya busca |
| CORS | No mencionado | Configuración explícita en FastAPI |
| Frontend state | Sin especificar | useState + useEffect, sin librerías de estado |
| Orden de build | No especificado | Orden fijo para evitar bloqueos |

---

## Orden de construcción (obligatorio)

```
Fase 1 → Backend local
Fase 2 → Tests locales con curl
Fase 3 → Deploy Railway + PostgreSQL
Fase 4 → Frontend
Fase 5 → Alexa
```

No saltar fases. Alexa siempre al final.

---

## Stack técnico definitivo

### Backend
- Python 3.11+
- FastAPI
- Uvicorn
- PostgreSQL (Railway addon, gratis en plan Hobby)
- SQLAlchemy (ORM)
- HTTPX (async, mejor que requests para FastAPI)
- python-dotenv

### Frontend
- React 18
- Vite
- TypeScript
- useState + useEffect (sin Redux, sin Zustand)
- CSS modules o Tailwind (lo que Codex prefiera, especificar antes de generar)

### Infraestructura
- Backend: Railway
- Frontend: Vercel (más sencillo que Railway para frontends)
- DB: PostgreSQL addon de Railway

---

## Estructura del proyecto

```
miapp-compra/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py           ← FastAPI app, CORS, routers
│   │   ├── config.py         ← Variables de entorno (nuevo)
│   │   ├── database.py       ← SQLAlchemy + PostgreSQL
│   │   ├── models.py         ← Modelos ORM
│   │   ├── schemas.py        ← Pydantic schemas
│   │   ├── alexa.py          ← Helpers Alexa
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── mercadona_service.py
│   │       ├── search_index.py       ← NUEVO: índice FTS
│   │       └── shopping_list_service.py
│   ├── requirements.txt
│   ├── Procfile
│   ├── README.md
│   └── .gitignore
│
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── api.ts
│       ├── types.ts
│       ├── hooks/
│       │   ├── useSearch.ts          ← NUEVO
│       │   └── useShoppingList.ts    ← NUEVO
│       ├── components/
│       │   ├── ProductCard.tsx
│       │   ├── ShoppingList.tsx
│       │   ├── SearchBar.tsx
│       │   └── CategorySelector.tsx
│       └── styles.css
│
└── README.md
```

---

## Fase 1: Backend local

### 1.1 Configuración base

Crear `backend/app/config.py`:

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str = "sqlite:///./local.db"  # fallback local
    mercadona_base_url: str = "https://tienda.mercadona.es/api"
    cache_ttl_categories: int = 21600   # 6 horas en segundos
    cache_ttl_products: int = 3600      # 1 hora en segundos
    cors_origins: list[str] = ["http://localhost:5173"]

    class Config:
        env_file = ".env"

settings = Settings()
```

En Railway se sobreescribirá `DATABASE_URL` con la URL de PostgreSQL automáticamente.

### 1.2 CORS (obligatorio, sin esto el frontend no funciona)

En `backend/app/main.py`:

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

En Railway añadir variable de entorno:
```
CORS_ORIGINS=["https://tu-frontend.vercel.app"]
```

### 1.3 Base de datos

Usar SQLAlchemy con compatibilidad SQLite (local) y PostgreSQL (Railway).

No usar `sqlite:///` con paths absolutos en Railway. Usar siempre `DATABASE_URL` del entorno.

**Tablas necesarias:**

```
shopping_items
  id, product_id, product_name, brand, packaging,
  thumbnail, unit_price, bulk_price, quantity,
  source, alexa_user_id, created_at

product_cache
  id, product_id, normalized_json, updated_at

category_cache
  id, category_id, raw_json, updated_at

search_index
  id, product_id, display_name, brand, slug,
  packaging, category_name, searchable_text
  (campo concatenado para FTS)
```

### 1.4 Servicio Mercadona

`backend/app/services/mercadona_service.py`

Funciones:
```python
async def get_categories() -> list[dict]
async def get_category(category_id: int) -> dict
async def get_product(product_id: str) -> dict
async def _fetch_with_cache(url: str, cache_key: str, ttl: int) -> dict
async def _normalize_product(raw: dict, category_name: str = "") -> dict
```

Normalización de producto:
```python
def _normalize_product(raw: dict, category_name: str = "") -> dict:
    price = raw.get("price_instructions", {})
    return {
        "id": str(raw.get("id", "")),
        "display_name": raw.get("display_name", ""),
        "brand": raw.get("brand", ""),
        "packaging": raw.get("packaging", ""),
        "thumbnail": raw.get("thumbnail", ""),
        "share_url": raw.get("share_url", ""),
        "unit_price": float(price.get("unit_price") or 0),
        "bulk_price": float(price.get("bulk_price") or 0),
        "unit_size": float(price.get("unit_size") or 0),
        "size_format": price.get("size_format", ""),
        "reference_price": float(price.get("reference_price") or 0),
        "reference_format": price.get("reference_format", ""),
        "category_name": category_name,
    }
```

Importante: castear siempre a float porque algunos precios vienen como string desde Mercadona.

Headers recomendados para las peticiones:
```python
headers = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json",
    "Accept-Language": "es-ES,es;q=0.9",
}
```

Timeout: 10 segundos. Reintentos: 2.

### 1.5 Índice de búsqueda (FTS)

`backend/app/services/search_index.py`

Estrategia:
1. Al arrancar la app, lanzar tarea en background: `asyncio.create_task(build_index())`
2. `build_index()` descarga todas las categorías, recorre subcategorías, descarga productos y los inserta en `search_index`
3. La búsqueda consulta SQLite/PostgreSQL con `ILIKE %query%` o FTS según el motor
4. El índice se reconstruye cada 6 horas (mismo TTL que categorías)

```python
async def build_index():
    """Ejecutar en background al arrancar. No bloquea."""
    categories = await get_categories()
    for cat in categories:
        for subcat in cat.get("categories", []):
            products = await get_category(subcat["id"])
            await upsert_search_index(products, subcat["name"])

async def search_products(query: str, limit: int = 20) -> list[dict]:
    """Busca en el índice local. Rápido."""
    ...
```

Estado del índice: añadir endpoint `GET /api/search/status` que devuelva si el índice está listo y cuántos productos tiene.

### 1.6 Endpoints REST

```
GET  /                          → info básica
GET  /health                    → {"status": "ok", "index_ready": bool, "products_indexed": int}
GET  /api/categories            → lista categorías
GET  /api/categories/{id}       → subcategoría con productos
GET  /api/products/{id}         → producto individual
GET  /api/products/search?q=    → búsqueda en índice local
GET  /api/search/status         → estado del índice (NUEVO)
GET  /api/shopping-list         → lista actual
POST /api/shopping-list/items   → añadir producto
DELETE /api/shopping-list/items/{id}  → eliminar item
DELETE /api/shopping-list       → vaciar lista
POST /alexa                     → endpoint Alexa
```

**Orden de definición de rutas en FastAPI:**
Definir `/api/products/search` ANTES de `/api/products/{product_id}`, si no FastAPI interpretará "search" como un product_id.

```python
@router.get("/products/search")   # primero
async def search(q: str): ...

@router.get("/products/{product_id}")  # después
async def get_product(product_id: str): ...
```

---

## Fase 2: Tests locales

Antes de subir nada a Railway, verificar con curl:

```bash
# Salud
curl http://localhost:8000/health

# Estado índice (esperar unos segundos tras arrancar)
curl http://localhost:8000/api/search/status

# Categorías
curl http://localhost:8000/api/categories

# Categoría concreta
curl http://localhost:8000/api/categories/112

# Producto
curl http://localhost:8000/api/products/4241

# Búsqueda
curl "http://localhost:8000/api/products/search?q=aceite"

# Añadir a lista
curl -X POST http://localhost:8000/api/shopping-list/items \
  -H "Content-Type: application/json" \
  -d '{"product_id": "4241", "quantity": 1}'

# Ver lista
curl http://localhost:8000/api/shopping-list

# Eliminar item
curl -X DELETE http://localhost:8000/api/shopping-list/items/1

# Vaciar lista
curl -X DELETE http://localhost:8000/api/shopping-list
```

No continuar a Fase 3 hasta que todos estos comandos respondan correctamente.

---

## Fase 3: Deploy Railway + PostgreSQL

### Pasos manuales (usuario)

1. Crear repositorio en GitHub y subir el proyecto
2. Entrar en [railway.app](https://railway.app)
3. New Project → Deploy from GitHub repo → seleccionar repo
4. En la configuración del servicio: Root Directory = `backend`
5. Añadir PostgreSQL: en el proyecto, `+ New` → Database → PostgreSQL
6. Railway conecta automáticamente `DATABASE_URL` al servicio backend
7. Añadir variables de entorno en Railway:
   ```
   CORS_ORIGINS=["https://tu-frontend.vercel.app","http://localhost:5173"]
   ```
8. Esperar deploy (2-3 minutos)
9. Copiar URL pública HTTPS del servicio

### Verificar deploy

```bash
curl https://URL-RAILWAY/health
curl https://URL-RAILWAY/api/search/status
```

Si `/health` responde pero `/api/search/status` muestra `index_ready: false`, esperar 1-2 minutos a que el índice se construya.

---

## Fase 4: Frontend

### 4.1 Gestión de estado

Sin librerías externas. Usar únicamente:
- `useState` para estado local de componentes
- `useEffect` para llamadas a API
- Custom hooks para lógica reutilizable

### 4.2 Custom hooks

`src/hooks/useSearch.ts`:
```typescript
export function useSearch() {
  const [results, setResults] = useState<Product[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const search = async (query: string) => { ... }

  return { results, loading, error, search }
}
```

`src/hooks/useShoppingList.ts`:
```typescript
export function useShoppingList() {
  const [items, setItems] = useState<ShoppingItem[]>([])
  const [total, setTotal] = useState(0)

  const addItem = async (productId: string, quantity: number) => { ... }
  const removeItem = async (itemId: number) => { ... }
  const clearList = async () => { ... }
  const refresh = async () => { ... }

  return { items, total, addItem, removeItem, clearList, refresh }
}
```

### 4.3 Tipos TypeScript

`src/types.ts`:
```typescript
export interface Product {
  id: string
  display_name: string
  brand: string
  packaging: string
  thumbnail: string
  share_url: string
  unit_price: number
  bulk_price: number
  unit_size: number
  size_format: string
  reference_price: number
  reference_format: string
  category_name: string
}

export interface ShoppingItem {
  id: number
  product_id: string | null
  product_name: string
  brand: string
  packaging: string
  thumbnail: string
  unit_price: number | null
  bulk_price: number | null
  quantity: number
  source: string
  created_at: string
}
```

### 4.4 Variable de entorno

`src/api.ts`:
```typescript
const BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"
```

`.env.local` (no subir a git):
```
VITE_API_BASE_URL=http://localhost:8000
```

En Vercel, configurar:
```
VITE_API_BASE_URL=https://URL-RAILWAY
```

### 4.5 Pantallas

**Buscador** (pantalla principal):
- Input de búsqueda con debounce de 400ms
- Grid de ProductCards con imagen, nombre, marca, formato, precio
- Botón "Añadir" en cada card
- Indicador de carga mientras busca
- Mensaje si el índice aún no está listo

**Lista de la compra** (panel lateral o pestaña):
- Listado de items con cantidad y precio
- Total estimado: `sum(unit_price * quantity)`
- Si `unit_price` es null o 0: mostrar "Precio no disponible"
- Botón eliminar por item
- Botón vaciar lista

**Categorías** (opcional en v1, pero recomendada):
- Lista de categorías principales
- Al seleccionar: mostrar subcategorías
- Al seleccionar subcategoría: mostrar productos

### 4.6 Deploy en Vercel

1. Conectar repo GitHub a Vercel
2. Framework preset: Vite
3. Root Directory: `frontend`
4. Build Command: `npm run build`
5. Output Directory: `dist`
6. Añadir variable de entorno: `VITE_API_BASE_URL=https://URL-RAILWAY`

---

## Fase 5: Alexa

### 5.1 Intents (v1, simplificados)

Eliminar `SearchProductIntent`. Solo estos:

- `AddProductIntent` → busca y añade en un solo paso
- `ListProductsIntent` → lee la lista
- `ClearListIntent` → vacía la lista
- `AMAZON.HelpIntent`
- `AMAZON.CancelIntent`
- `AMAZON.StopIntent`

### 5.2 Helpers en alexa.py

```python
def build_response(text: str, end_session: bool = True) -> dict:
    return {
        "version": "1.0",
        "response": {
            "outputSpeech": {"type": "PlainText", "text": text},
            "shouldEndSession": end_session,
        }
    }

def get_intent(body: dict) -> str | None:
    return body.get("request", {}).get("intent", {}).get("name")

def get_slot(body: dict, slot_name: str) -> str | None:
    slots = body.get("request", {}).get("intent", {}).get("slots", {})
    return slots.get(slot_name, {}).get("value")

def get_user_id(body: dict) -> str:
    return body.get("session", {}).get("user", {}).get("userId", "anonymous")
```

### 5.3 Lógica AddProductIntent

```python
async def handle_add_product(body: dict) -> dict:
    producto = get_slot(body, "producto")
    user_id = get_user_id(body)

    if not producto:
        return build_response("No he entendido qué producto quieres añadir.")

    results = await search_products(producto, limit=1)

    if results:
        item = results[0]
        await add_item(
            product_id=item["id"],
            product_name=item["display_name"],
            quantity=1,
            alexa_user_id=user_id
        )
        return build_response(f"He añadido {item['display_name']} a tu lista.")
    else:
        await add_item(
            product_id=None,
            product_name=producto,
            quantity=1,
            alexa_user_id=user_id
        )
        return build_response(
            f"No encontré ese producto en Mercadona, "
            f"pero he añadido {producto} como producto manual."
        )
```

### 5.4 Timeout Alexa

Alexa requiere respuesta en menos de 3 segundos. Si la búsqueda en el índice local no ha terminado de construirse, responder directamente:

```python
try:
    results = await asyncio.wait_for(search_products(producto), timeout=2.5)
except asyncio.TimeoutError:
    results = []
```

### 5.5 Interaction Model JSON

```json
{
  "interactionModel": {
    "languageModel": {
      "invocationName": "mi app",
      "intents": [
        {
          "name": "AddProductIntent",
          "slots": [{"name": "producto", "type": "AMAZON.SearchQuery"}],
          "samples": [
            "añade {producto}",
            "mete {producto} en la lista",
            "agrega {producto}",
            "pon {producto} en la compra",
            "añade {producto} a la lista"
          ]
        },
        {
          "name": "ListProductsIntent",
          "slots": [],
          "samples": [
            "qué tengo en la lista",
            "lee mi lista",
            "dime mi lista de la compra",
            "qué hay en la lista"
          ]
        },
        {
          "name": "ClearListIntent",
          "slots": [],
          "samples": [
            "vacía la lista",
            "borra la lista",
            "limpia la lista de la compra",
            "elimina toda la lista"
          ]
        },
        {"name": "AMAZON.HelpIntent", "samples": []},
        {"name": "AMAZON.CancelIntent", "samples": []},
        {"name": "AMAZON.StopIntent", "samples": []}
      ]
    }
  }
}
```

### 5.6 Pasos manuales Alexa (usuario)

1. Entrar en [developer.amazon.com](https://developer.amazon.com)
2. Crear skill:
   - Skill name: `MiApp`
   - Language: `Spanish (ES)`
   - Model: `Custom`
   - Hosting: `Provision your own`
   - Template: `Start from scratch`
3. En `Build → Endpoint → HTTPS`: pegar `https://URL-RAILWAY/alexa`
4. Seleccionar certificado: `My development endpoint is a sub-domain of a domain that has a wildcard certificate`
5. En `Build → Interaction Model → JSON Editor`: pegar el JSON de arriba
6. Pulsar `Build Model`
7. Probar en `Test` con frases de prueba

---

## Variables de entorno resumen

### Backend (Railway)

```
DATABASE_URL=postgresql://...  ← Railway lo pone automáticamente
CORS_ORIGINS=["https://tu-app.vercel.app","http://localhost:5173"]
MERCADONA_BASE_URL=https://tienda.mercadona.es/api
CACHE_TTL_CATEGORIES=21600
CACHE_TTL_PRODUCTS=3600
```

### Frontend (Vercel)

```
VITE_API_BASE_URL=https://URL-RAILWAY
```

---

## requirements.txt definitivo

```txt
fastapi>=0.111.0
uvicorn[standard]>=0.29.0
sqlalchemy>=2.0.0
psycopg2-binary>=2.9.0
httpx>=0.27.0
pydantic-settings>=2.0.0
python-dotenv>=1.0.0
aiohttp>=3.9.0
```

## Procfile

```
web: uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

---

## Criterios de aceptación (actualizados)

### Backend

- [ ] `GET /health` responde `{"status": "ok"}`
- [ ] `GET /api/search/status` informa del índice
- [ ] `GET /api/categories` devuelve categorías Mercadona
- [ ] `GET /api/categories/112` devuelve productos
- [ ] `GET /api/products/4241` devuelve producto normalizado con precios como float
- [ ] `GET /api/products/search?q=aceite` devuelve resultados en menos de 500ms (tras índice listo)
- [ ] CORS configurado: frontend puede llamar al backend sin errores
- [ ] PostgreSQL en Railway: datos persisten tras redeploy

### Frontend

- [ ] Búsqueda muestra resultados con imagen, nombre, precio
- [ ] Botón añadir funciona y actualiza la lista
- [ ] Total estimado es correcto
- [ ] Productos sin precio muestran "Precio no disponible"
- [ ] App usable en móvil

### Alexa

- [ ] `abre mi app` lanza la skill
- [ ] `añade leche` añade producto a la lista
- [ ] `qué tengo en la lista` lee los productos
- [ ] `vacía la lista` funciona
- [ ] Respuesta en menos de 3 segundos

### Infraestructura

- [ ] Backend en Railway con PostgreSQL
- [ ] Frontend en Vercel con `VITE_API_BASE_URL` configurada
- [ ] Alexa endpoint apunta a Railway

---

## Mejoras futuras (sin cambios respecto al plan original)

- PostgreSQL → ya está en v1, no es mejora futura
- Login de usuarios
- Account Linking real con Alexa
- Confirmación conversacional de Alexa
- Historial de precios
- Alertas de bajada de precio
- Favoritos
- Recetas
- Sugerencias inteligentes
- App móvil nativa
