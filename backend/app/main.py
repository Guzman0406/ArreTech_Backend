from fastapi import FastAPI

from app.core.error_handlers import register_error_handlers
from app.modules.auth.router import router as auth_router
from app.modules.roles.router import router as roles_router
from app.modules.usuarios.router import router as usuarios_router
from app.modules.productos.router import router as productos_router
from app.modules.clientes.router import router as clientes_router
from app.modules.movimientos.router import router as movimientos_router
from app.modules.tickets.router import router as tickets_router
from app.modules.ventas.router import router as ventas_router
from app.modules.catalogo.router import router as catalogo_router
from app.modules.bitacora.router import router as bitacora_router

app = FastAPI(
    title="ArreTech API",
    description="API con autenticación para el control de inventario y reparaciones de ArreTech.",
    version="0.1.0",
)

register_error_handlers(app)
app.include_router(auth_router)
app.include_router(roles_router)
app.include_router(usuarios_router)
app.include_router(productos_router)
app.include_router(clientes_router)
app.include_router(movimientos_router)
app.include_router(tickets_router)
app.include_router(ventas_router)
app.include_router(catalogo_router)
app.include_router(bitacora_router)

@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok"}