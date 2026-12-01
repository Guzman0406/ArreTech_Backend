import asyncio

from app.core.database import AsyncSessionLocal
from app.core.security import hashear_contrasena
from app.modules.clientes.repository import crear_cliente, obtener_cliente_por_telefono
from app.modules.productos.repository import obtener_producto_por_nombre
from app.modules.productos.schemas import ProductoCreate
from app.modules.productos.service import crear as crear_producto
from app.modules.roles.repository import crear_rol, obtener_rol_por_nombre
from app.modules.tickets.repository import listar_tickets
from app.modules.tickets.schemas import DetalleAgregar, TicketActualizar, TicketCreate
from app.modules.tickets.service import actualizar as actualizar_ticket, agregar_pieza, crear as crear_ticket
from app.modules.usuarios.repository import (
    actualizar_usuario,
    crear_usuario,
    obtener_usuario_por_numero_empleado,
)
from app.modules.ventas.repository import listar_ventas
from app.modules.ventas.schemas import ItemVenta, VentaCreate
from app.modules.ventas.service import crear as crear_venta

ROLES = [
    ("Administrador", "Acceso total: crea usuarios y productos, consulta auditoria, y tambien puede vender y atender tickets."),
    ("Bodega", "Registra entradas y salidas de inventario con precios ya puestos por el Admin."),
    ("Ventas/Caja", "Registra clientes, abre tickets en recepcion, vende piezas directo y marca tickets como entregados."),
    ("Técnicos", "Diagnostica, repara, agrega piezas al ticket y pone evidencias."),
]

USUARIOS = [
    {"rol": "Administrador", "numero_empleado": "EMP-001", "nombre": "Admin", "apellido": "Demo", "correo": "admin@arretech.com", "contrasena": "243715", "telefono": None},
    {"rol": "Ventas/Caja", "numero_empleado": "EMP-002", "nombre": "Caja", "apellido": "Demo", "correo": "ventas@arretech.com", "contrasena": "243681", "telefono": None},
    {"rol": "Bodega", "numero_empleado": "EMP-003", "nombre": "Bodega", "apellido": "Demo", "correo": "bodega@arretech.com", "contrasena": "fercho123", "telefono": None},
    {"rol": "Técnicos", "numero_empleado": "EMP-004", "nombre": "Tecnico", "apellido": "Demo", "correo": "tecnico@arretech.com", "contrasena": "fercho123", "telefono": None},
]

PRODUCTOS = [
    {"nombre": "RAM 8GB", "precio": 650, "stock_actual": 10, "stock_minimo": 3},
    {"nombre": "SSD 480GB", "precio": 750, "stock_actual": 8, "stock_minimo": 2},
    {"nombre": "Disco Duro 1TB", "precio": 900, "stock_actual": 5, "stock_minimo": 2},
    {"nombre": "Pantalla 15.6 pulgadas", "precio": 1400, "stock_actual": 3, "stock_minimo": 1},
    {"nombre": "Teclado", "precio": 350, "stock_actual": 12, "stock_minimo": 4},
    {"nombre": "Bateria", "precio": 600, "stock_actual": 4, "stock_minimo": 1},
    {"nombre": "Pasta Termica", "precio": 120, "stock_actual": 20, "stock_minimo": 5},
    {"nombre": "Cargador Universal", "precio": 450, "stock_actual": 6, "stock_minimo": 2},
]

CLIENTES = [
    {"nombre": "Cliente Demo 1", "telefono": "961-000-0001", "correo": None},
    {"nombre": "Cliente Demo 2", "telefono": "961-000-0002", "correo": None},
]


async def seed() -> None:
    async with AsyncSessionLocal() as db:
        roles_por_nombre = {}

        for nombre, descripcion in ROLES:
            rol = await obtener_rol_por_nombre(db, nombre)
            if rol is None:
                rol = await crear_rol(db, nombre, descripcion)
                print(f"Rol creado: {nombre}")
            else:
                print(f"Rol ya existia: {nombre}")
            roles_por_nombre[nombre] = rol

        for datos in USUARIOS:
            existente = await obtener_usuario_por_numero_empleado(db, datos["numero_empleado"])

            if existente is not None:
                if existente.correo != datos["correo"]:
                    actualizar_usuario(db, existente, {"correo": datos["correo"]})
                    await db.commit()
                    print(f"Usuario actualizado: {datos['numero_empleado']} -> {datos['correo']}")
                else:
                    print(f"Usuario ya existia: {datos['correo']}")
                continue

            rol = roles_por_nombre[datos["rol"]]
            contrasena_hash = hashear_contrasena(datos["contrasena"])

            crear_usuario(
                db,
                id_rol=rol.id,
                numero_empleado=datos["numero_empleado"],
                nombre=datos["nombre"],
                apellido=datos["apellido"],
                correo=datos["correo"],
                contrasena_hash=contrasena_hash,
                telefono=datos["telefono"],
            )
            await db.commit()
            print(f"Usuario creado: {datos['correo']} ({datos['rol']})")

        admin = await obtener_usuario_por_numero_empleado(db, "EMP-001")
        caja = await obtener_usuario_por_numero_empleado(db, "EMP-002")
        tecnico = await obtener_usuario_por_numero_empleado(db, "EMP-004")

        for datos in PRODUCTOS:
            existente = await obtener_producto_por_nombre(db, datos["nombre"])
            if existente is not None:
                print(f"Producto ya existia: {datos['nombre']}")
                continue

            await crear_producto(
                db,
                admin,
                ProductoCreate(
                    nombre=datos["nombre"],
                    descripcion=None,
                    categoria=None,
                    precio=datos["precio"],
                    stock_actual=datos["stock_actual"],
                    stock_minimo=datos["stock_minimo"],
                ),
            )
            print(f"Producto creado: {datos['nombre']}")

        clientes_creados = {}
        for datos in CLIENTES:
            existente = await obtener_cliente_por_telefono(db, datos["telefono"])
            if existente is not None:
                print(f"Cliente ya existia: {datos['telefono']}")
                clientes_creados[datos["telefono"]] = existente
                continue

            cliente = await crear_cliente(
                db,
                nombre=datos["nombre"],
                telefono=datos["telefono"],
                correo=datos["correo"],
            )
            clientes_creados[datos["telefono"]] = cliente
            print(f"Cliente creado: {datos['nombre']} ({datos['telefono']})")

        tickets_existentes = await listar_tickets(db)
        ya_existe_ticket_demo = any(t.descripcion_problema == "Laptop que no enciende" for t in tickets_existentes)

        if ya_existe_ticket_demo:
            print("Ticket demo ya existia")
        else:
            cliente_1 = clientes_creados["961-000-0001"]
            ticket = await crear_ticket(
                db,
                caja,
                TicketCreate(
                    cliente_uuid=str(cliente_1.uuid),
                    tipo_equipo="Laptop",
                    equipo_modelo="Generico",
                    numero_serie=None,
                    especificaciones=None,
                    descripcion_problema="Laptop que no enciende",
                    fecha_entrega=None,
                ),
            )

            ticket = await actualizar_ticket(
                db,
                caja,
                "Ventas/Caja",
                ticket.uuid,
                TicketActualizar(tecnico_uuid=str(tecnico.uuid)),
            )

            ssd = await obtener_producto_por_nombre(db, "SSD 480GB")
            await agregar_pieza(
                db,
                ticket.uuid,
                tecnico,
                "Técnicos",
                DetalleAgregar(producto_uuid=str(ssd.uuid), cantidad=1),
            )
            print("Ticket demo creado, con tecnico asignado y 1 SSD agregado")

        ventas_existentes = await listar_ventas(db)
        if ventas_existentes:
            print("Ya existian ventas, no se crea la venta demo")
        else:
            ram = await obtener_producto_por_nombre(db, "RAM 8GB")
            await crear_venta(
                db,
                caja,
                VentaCreate(cliente_uuid=None, items=[ItemVenta(producto_uuid=str(ram.uuid), cantidad=1)]),
            )
            print("Venta demo creada, 1 RAM")


if __name__ == "__main__":
    asyncio.run(seed())