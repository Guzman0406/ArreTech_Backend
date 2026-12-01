# ArreTech — Backend

Sistema de inventario y reparaciones para una tienda de cómputo ficticia. Permite registrar productos, clientes, movimientos de inventario, tickets de servicio técnico (reparaciones) y ventas directas de piezas, con control de acceso por rol y una bitácora de auditoría.

Proyecto académico (Bases de Datos), arquitectura DDD + hexagonal.

## Stack

- **Python 3.11** + **FastAPI**
- **PostgreSQL** (SQLAlchemy 2 async + asyncpg)
- **Alembic** para migraciones
- **JWT** (PyJWT) + **bcrypt** para autenticación
- **Docker Compose** para desarrollo local
- **pytest** + **pytest-asyncio** para pruebas
- Despliegue: **Render** (API) + **Neon** (PostgreSQL)

## Arquitectura

Cada módulo de negocio vive en `app/modules/<modulo>/` con 5 archivos fijos:

| Archivo | Qué hace |
|---|---|
| `models.py` | Tabla de SQLAlchemy |
| `schemas.py` | Los mensajes que entran y salen (Pydantic) |
| `service.py` | La regla de negocio — el trabajo de verdad |
| `repository.py` | Consultas a la base de datos |
| `router.py` | La ruta de FastAPI, revisa token y rol, llama al servicio |

## Módulos

- **auth** — login con JWT 
- **roles** / **usuarios** — control de acceso (Administrador, Bodega, Ventas/Caja, Técnicos)
- **productos** — catálogo, precios y stock
- **clientes** — registro de clientes 
- **movimientos** — entradas y salidas manuales de inventario
- **tickets** — recepción y reparación de equipos: abrir ticket, cambiar estado, agregar/quitar piezas (con descuento/devolución de stock atómico)
- **ventas** — venta directa de piezas en mostrador (carrito de varios productos en una sola venta)
- **catalogo** — vista de solo lectura que junta tickets + ventas en un solo feed
- **bitacora** — auditoría de solo lectura (solo Administrador)

## Cómo correr en local

1. Copia `backend/.env.example` a `backend/.env` y ajusta lo que haga falta (los valores por defecto ya funcionan con el `docker-compose.yml`).
2. Levanta los contenedores:
   ```bash
   docker compose up -d --build
   ```
3. Aplica las migraciones:
   ```bash
   docker compose exec api alembic upgrade head
   ```
4. Carga los datos de demo (usuarios, productos, clientes, un ticket y una venta de ejemplo):
   ```bash
   docker compose exec api python -m app.seed.seed_demo
   ```
5. La API queda en `http://localhost:8004`. Revisa que esté viva:
   ```bash
   curl http://localhost:8004/health
   ```


## Pruebas

```bash
docker compose exec api pytest -v
```

## Migraciones

Cada cambio de tablas es una migración nueva, revisada antes de aplicarla:
```bash
docker compose exec api alembic revision --autogenerate -m "nombre_del_cambio"
docker compose exec api alembic upgrade head
```

## Formato de respuesta de la API

Éxito:
```json
{ "success": true, "data": { "...": "..." }, "message": "..." }
```

Error:
```json
{ "success": false, "error": { "code": "CODIGO", "message": "mensaje en español" } }
```

Todas las rutas van bajo `/api/v1/`, salvo `GET /health` y `POST /api/v1/auth/login`, y requieren el token en `Authorization: Bearer <token>`.

## Despliegue

Backend en **Render**, base de datos en **Neon**. El contenedor corre en el puerto fijo `8004` (`sh -c "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8004"`), con SSL activado para la conexión a Neon solo cuando `APP_ENV=production`.

