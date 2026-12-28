import sqlite3
import hashlib
import secrets
from pathlib import Path
from datetime import datetime


DB_PATH = Path("fusiona.db")

def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_database():
    with get_connection() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS configuracion(
            clave TEXT PRIMARY KEY,
            valor TEXT
        );

        CREATE TABLE IF NOT EXISTS usuarios(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario TEXT NOT NULL UNIQUE,
            nombre TEXT NOT NULL,
            rol TEXT NOT NULL DEFAULT 'empleado',
            password_salt TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            activo INTEGER NOT NULL DEFAULT 1,
            creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE TABLE IF NOT EXISTS cuentas_corrientes(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cliente_id INTEGER NOT NULL,
            venta_id INTEGER NOT NULL,
            fecha TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

            importe_original REAL NOT NULL,
            importe_pagado REAL NOT NULL DEFAULT 0,
            saldo_pendiente REAL NOT NULL,

            estado TEXT NOT NULL DEFAULT 'ABIERTA',

            observaciones TEXT,

            FOREIGN KEY(cliente_id)
                REFERENCES clientes(id),

            FOREIGN KEY(venta_id)
                REFERENCES ventas(id)
        );

        CREATE TABLE IF NOT EXISTS movimientos_cuenta_corriente(
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            cuenta_id INTEGER NOT NULL,

            fecha TEXT NOT NULL
                DEFAULT CURRENT_TIMESTAMP,

            importe REAL NOT NULL,

            medio_pago TEXT,

            observaciones TEXT,

            usuario TEXT,

            FOREIGN KEY(cuenta_id)
                REFERENCES cuentas_corrientes(id)
                ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS permisos_usuario(
            usuario_id INTEGER PRIMARY KEY,

            puede_configurar INTEGER NOT NULL DEFAULT 0,

            puede_editar_productos INTEGER NOT NULL DEFAULT 0,
            puede_editar_stock INTEGER NOT NULL DEFAULT 0,
            puede_ver_movimientos INTEGER NOT NULL DEFAULT 0,
            puede_abrir_cerrar_caja INTEGER NOT NULL DEFAULT 0,
            puede_registrar_egresos INTEGER NOT NULL DEFAULT 0,

            puede_administrar_clientes INTEGER NOT NULL DEFAULT 0,
            puede_administrar_proveedores INTEGER NOT NULL DEFAULT 0,
            puede_administrar_compras INTEGER NOT NULL DEFAULT 0,
            puede_administrar_cuentas_corrientes INTEGER NOT NULL DEFAULT 0,
            puede_administrar_depositos INTEGER NOT NULL DEFAULT 0,
            puede_producir INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS auditoria(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER,
            usuario TEXT NOT NULL,
            accion TEXT NOT NULL,
            modulo TEXT NOT NULL,
            detalle TEXT,
            fecha TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS unidades(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL UNIQUE,
            activo INTEGER NOT NULL DEFAULT 1,
            orden INTEGER NOT NULL DEFAULT 9999
        );

        CREATE TABLE IF NOT EXISTS categorias(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL UNIQUE,
            activo INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS productos(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT UNIQUE,
            codigo_barras TEXT,
            nombre TEXT NOT NULL,
            descripcion TEXT,
            unidad TEXT NOT NULL,
            precio_compra REAL NOT NULL DEFAULT 0,
            precio_venta REAL NOT NULL DEFAULT 0,
            precio_actualizado_en TEXT,
            stock REAL NOT NULL DEFAULT 0,
            stock_minimo REAL NOT NULL DEFAULT 0,
            notas TEXT,
            activo INTEGER NOT NULL DEFAULT 1,
            creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS tareas(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tipo TEXT NOT NULL,
            titulo TEXT NOT NULL,
            descripcion TEXT,
            estado TEXT NOT NULL DEFAULT 'pendiente',
            origen_usuario TEXT,
            resuelto_por TEXT,
            referencia TEXT,
            codigo_barras TEXT,
            fecha_creacion TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            fecha_resolucion TEXT
        );

        CREATE TABLE IF NOT EXISTS caja_sesiones(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER NOT NULL,
            apertura REAL NOT NULL DEFAULT 0,
            aporte_concepto TEXT,
            aporte_medio TEXT,
            estado TEXT NOT NULL DEFAULT 'abierta',
            abierta_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            cerrada_en TEXT,
            cierre_declarado REAL,
            cierre_calculado REAL
        );


        CREATE TABLE IF NOT EXISTS clientes(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            telefono TEXT,
            email TEXT,
            dni_cuit TEXT,
            direccion TEXT,
            observaciones TEXT,
            activo INTEGER NOT NULL DEFAULT 1,
            creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
 
        CREATE TABLE IF NOT EXISTS proveedores(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            telefono TEXT,
            email TEXT,
            dni_cuit TEXT,
            direccion TEXT,
            observaciones TEXT,
            activo INTEGER NOT NULL DEFAULT 1,
            creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
 
        CREATE TABLE IF NOT EXISTS ventas(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            numero INTEGER NOT NULL UNIQUE,
            usuario_id INTEGER NOT NULL,
            cliente_id INTEGER,
            total REAL NOT NULL DEFAULT 0,
            forma_pago TEXT NOT NULL,
            estado TEXT NOT NULL DEFAULT 'finalizada',
            estado_facturacion TEXT NOT NULL DEFAULT 'sin_facturar',
            fecha TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS detalle_ventas(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            venta_id INTEGER NOT NULL,
            producto_id INTEGER,
            descripcion TEXT NOT NULL,
            cantidad REAL NOT NULL,
            unidad TEXT NOT NULL,
            precio_unitario REAL NOT NULL,
            subtotal REAL NOT NULL,
            temporal INTEGER NOT NULL DEFAULT 0,
            codigo_barras TEXT
        );

        CREATE TABLE IF NOT EXISTS pagos_venta(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            venta_id INTEGER NOT NULL,
            medio TEXT NOT NULL,
            importe REAL NOT NULL,
            referencia TEXT,
            banco_billetera TEXT,
            nombre_pagador TEXT,
            documento_pagador TEXT,
            posnet TEXT,
            ultimos4 TEXT,
            cupon_lote TEXT,
            comprobante_pendiente INTEGER NOT NULL DEFAULT 0
        );


        CREATE TABLE IF NOT EXISTS tickets_emitidos(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            venta_id INTEGER NOT NULL,
            numero_venta INTEGER NOT NULL,
            tipo TEXT NOT NULL DEFAULT 'no_fiscal',
            impreso INTEGER NOT NULL DEFAULT 0,
            fecha_creacion TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            fecha_impresion TEXT,
            terminal TEXT,
            usuario_id INTEGER,
            contenido TEXT
        );

        CREATE TABLE IF NOT EXISTS ventas_suspendidas(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER NOT NULL,
            cliente_nombre TEXT,
            carrito_json TEXT NOT NULL,
            creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS recuperacion_sesion(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER,
            modulo TEXT NOT NULL,
            titulo TEXT NOT NULL,
            detalle TEXT,
            referencia TEXT,
            estado TEXT NOT NULL DEFAULT 'pendiente',
            creada_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS movimientos_caja(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            caja_id INTEGER,
            usuario_id INTEGER,
            tipo TEXT NOT NULL,
            concepto TEXT NOT NULL,
            medio TEXT,
            importe REAL NOT NULL,
            fecha TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS ordenes_compra(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            numero INTEGER NOT NULL UNIQUE,
            proveedor_id INTEGER NOT NULL,
            estado TEXT NOT NULL DEFAULT 'Borrador',
            observaciones TEXT,
            usuario_id INTEGER,
            warehouse_id INTEGER,
            fecha TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            modificado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            total REAL NOT NULL DEFAULT 0,
            FOREIGN KEY(proveedor_id) REFERENCES proveedores(id),
            FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
        );

        CREATE TABLE IF NOT EXISTS detalle_orden_compra(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            orden_id INTEGER NOT NULL,
            producto_id INTEGER,
            descripcion TEXT,
            cantidad REAL NOT NULL,
            precio_unitario REAL NOT NULL,
            impuestos REAL NOT NULL DEFAULT 0,
            subtotal REAL NOT NULL,
            total REAL NOT NULL,
            cantidad_recibida REAL NOT NULL DEFAULT 0,
            FOREIGN KEY(orden_id) REFERENCES ordenes_compra(id) ON DELETE CASCADE,
            FOREIGN KEY(producto_id) REFERENCES productos(id)
        );

        CREATE TABLE IF NOT EXISTS recepciones_compra(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            orden_id INTEGER NOT NULL,
            usuario_id INTEGER,
            fecha TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            observaciones TEXT,
            tipo TEXT NOT NULL,
            total_recibido REAL NOT NULL DEFAULT 0,
            FOREIGN KEY(orden_id) REFERENCES ordenes_compra(id),
            FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
        );

        CREATE TABLE IF NOT EXISTS detalle_recepciones_compra(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recepcion_id INTEGER NOT NULL,
            orden_detalle_id INTEGER NOT NULL,
            producto_id INTEGER,
            cantidad_solicitada REAL NOT NULL,
            cantidad_recibida REAL NOT NULL,
            diferencia REAL NOT NULL,
            observaciones TEXT,
            precio_unitario REAL NOT NULL,
            FOREIGN KEY(recepcion_id) REFERENCES recepciones_compra(id) ON DELETE CASCADE,
            FOREIGN KEY(orden_detalle_id) REFERENCES detalle_orden_compra(id),
            FOREIGN KEY(producto_id) REFERENCES productos(id)
        );

        CREATE TABLE IF NOT EXISTS auditoria_compras(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            orden_id INTEGER,
            usuario_id INTEGER,
            usuario TEXT,
            accion TEXT NOT NULL,
            campo TEXT,
            valor_anterior TEXT,
            valor_nuevo TEXT,
            detalle TEXT,
            fecha TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(orden_id) REFERENCES ordenes_compra(id),
            FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
        );

        CREATE TABLE IF NOT EXISTS stock_config(
            producto_id INTEGER PRIMARY KEY,
            stock_minimo REAL NOT NULL DEFAULT 0,
            stock_critico REAL NOT NULL DEFAULT 0,
            punto_reposicion REAL NOT NULL DEFAULT 0,
            cantidad_recomendada REAL NOT NULL DEFAULT 0,
            alert_enabled INTEGER NOT NULL DEFAULT 1,
            prioridad INTEGER NOT NULL DEFAULT 1,
            modificado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(producto_id) REFERENCES productos(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS stock_alerts(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            producto_id INTEGER,
            tipo TEXT,
            nivel_activador REAL,
            existencia_actual REAL,
            fecha_hora TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            estado TEXT NOT NULL DEFAULT 'ACTIVA',
            usuario_id INTEGER,
            detalle TEXT,
            FOREIGN KEY(producto_id) REFERENCES productos(id),
            FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
        );
        
                CREATE TABLE IF NOT EXISTS materias_primas(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT UNIQUE,
            nombre TEXT NOT NULL,
            categoria TEXT,
            unidad TEXT NOT NULL,
            costo_promedio REAL NOT NULL DEFAULT 0,
            costo_ultimo REAL NOT NULL DEFAULT 0,
            stock REAL NOT NULL DEFAULT 0,
            stock_minimo REAL NOT NULL DEFAULT 0,
            notas TEXT,
            activo INTEGER NOT NULL DEFAULT 1,
            creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS movimientos_materia_prima(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            materia_prima_id INTEGER NOT NULL,
            tipo TEXT NOT NULL,
            cantidad REAL NOT NULL,
            stock_anterior REAL NOT NULL,
            stock_nuevo REAL NOT NULL,
            costo_unitario REAL,
            referencia TEXT,
            observacion TEXT,
            usuario TEXT,
            fecha TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(materia_prima_id)
                REFERENCES materias_primas(id)
        );
        
        CREATE TABLE IF NOT EXISTS ordenes_compra_mp(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            numero INTEGER NOT NULL UNIQUE,
            proveedor_id INTEGER NOT NULL,
            estado TEXT NOT NULL DEFAULT 'Borrador',
            observaciones TEXT,
            usuario_id INTEGER,
            warehouse_id INTEGER,
            fecha TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            modificado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            total REAL NOT NULL DEFAULT 0,

            FOREIGN KEY(proveedor_id)
                REFERENCES proveedores(id),

            FOREIGN KEY(usuario_id)
                REFERENCES usuarios(id)
        );

        CREATE TABLE IF NOT EXISTS detalle_orden_compra_mp(
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            orden_id INTEGER NOT NULL,

            materia_prima_id INTEGER,

            descripcion TEXT,

            cantidad REAL NOT NULL,

            precio_unitario REAL NOT NULL,

            subtotal REAL NOT NULL,

            total REAL NOT NULL,

            cantidad_recibida REAL NOT NULL DEFAULT 0,

            FOREIGN KEY(orden_id)
                REFERENCES ordenes_compra_mp(id)
                ON DELETE CASCADE,

            FOREIGN KEY(materia_prima_id)
                REFERENCES materias_primas(id)
        );

        CREATE TABLE IF NOT EXISTS recepciones_mp(
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            orden_id INTEGER NOT NULL,

            usuario_id INTEGER,

            fecha TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

            observaciones TEXT,

            total_recibido REAL NOT NULL DEFAULT 0,

            FOREIGN KEY(orden_id)
                REFERENCES ordenes_compra_mp(id),

            FOREIGN KEY(usuario_id)
                REFERENCES usuarios(id)
        );
        
                CREATE TABLE IF NOT EXISTS productos_terminados(
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            codigo TEXT UNIQUE,

            nombre TEXT NOT NULL,

            categoria TEXT,

            unidad TEXT NOT NULL,

            costo_produccion REAL NOT NULL DEFAULT 0,

            precio_venta REAL NOT NULL DEFAULT 0,

            stock REAL NOT NULL DEFAULT 0,

            stock_minimo REAL NOT NULL DEFAULT 0,

            notas TEXT,

            activo INTEGER NOT NULL DEFAULT 1,

            producto_comercial_id INTEGER UNIQUE,

            creado_en TEXT NOT NULL
                DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(producto_comercial_id)
                REFERENCES productos(id)
                ON DELETE SET NULL
        );
        
                CREATE TABLE IF NOT EXISTS movimientos_producto_terminado(
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            producto_terminado_id INTEGER NOT NULL,

            tipo TEXT NOT NULL,

            cantidad REAL NOT NULL,

            stock_anterior REAL NOT NULL,

            stock_nuevo REAL NOT NULL,

            referencia TEXT,

            observacion TEXT,

            usuario TEXT,

            fecha TEXT NOT NULL
                DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(producto_terminado_id)
                REFERENCES productos_terminados(id)
        );
        
        CREATE TABLE IF NOT EXISTS depositos(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT NOT NULL UNIQUE,
            nombre TEXT NOT NULL UNIQUE,
            descripcion TEXT,
            es_principal INTEGER NOT NULL DEFAULT 0,
            activo INTEGER NOT NULL DEFAULT 1,
            creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            CHECK(es_principal IN (0, 1)),
            CHECK(activo IN (0, 1))
        );

        CREATE TABLE IF NOT EXISTS stock_deposito(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            deposito_id INTEGER NOT NULL,
            producto_id INTEGER,
            materia_prima_id INTEGER,
            producto_terminado_id INTEGER,
            cantidad REAL NOT NULL DEFAULT 0,
            modificado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(deposito_id)
                REFERENCES depositos(id),

            FOREIGN KEY(producto_id)
                REFERENCES productos(id),

            FOREIGN KEY(materia_prima_id)
                REFERENCES materias_primas(id),

            FOREIGN KEY(producto_terminado_id)
                REFERENCES productos_terminados(id),

            CHECK(
                (
                    producto_id IS NOT NULL
                    AND materia_prima_id IS NULL
                    AND producto_terminado_id IS NULL
                )
                OR
                (
                    producto_id IS NULL
                    AND materia_prima_id IS NOT NULL
                    AND producto_terminado_id IS NULL
                )
                OR
                (
                    producto_id IS NULL
                    AND materia_prima_id IS NULL
                    AND producto_terminado_id IS NOT NULL
                )
            ),

            CHECK(cantidad >= 0)
        );

        CREATE UNIQUE INDEX IF NOT EXISTS
            ux_stock_deposito_producto
        ON stock_deposito(
            deposito_id,
            producto_id
        )
        WHERE producto_id IS NOT NULL;

        CREATE UNIQUE INDEX IF NOT EXISTS
            ux_stock_deposito_materia_prima
        ON stock_deposito(
            deposito_id,
            materia_prima_id
        )
        WHERE materia_prima_id IS NOT NULL;

        CREATE UNIQUE INDEX IF NOT EXISTS
            ux_stock_deposito_producto_terminado
        ON stock_deposito(
            deposito_id,
            producto_terminado_id
        )
        WHERE producto_terminado_id IS NOT NULL;

        CREATE TABLE IF NOT EXISTS movimientos_deposito(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            deposito_id INTEGER NOT NULL,
            stock_deposito_id INTEGER NOT NULL,
            tipo TEXT NOT NULL,
            cantidad REAL NOT NULL,
            stock_anterior REAL NOT NULL,
            stock_nuevo REAL NOT NULL,
            deposito_origen_id INTEGER,
            deposito_destino_id INTEGER,
            referencia TEXT,
            observacion TEXT,
            usuario TEXT,
            fecha TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(deposito_id)
                REFERENCES depositos(id),

            FOREIGN KEY(stock_deposito_id)
                REFERENCES stock_deposito(id),

            FOREIGN KEY(deposito_origen_id)
                REFERENCES depositos(id),

            FOREIGN KEY(deposito_destino_id)
                REFERENCES depositos(id),

            CHECK(stock_anterior >= 0),
            CHECK(stock_nuevo >= 0)
        );

        CREATE INDEX IF NOT EXISTS
            ix_movimientos_deposito_stock
        ON movimientos_deposito(
            stock_deposito_id,
            fecha
        );

        CREATE INDEX IF NOT EXISTS
            ix_movimientos_deposito_deposito
        ON movimientos_deposito(
            deposito_id,
            fecha
        );

        
        CREATE TABLE IF NOT EXISTS bom(
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            producto_terminado_id INTEGER NOT NULL,

            materia_prima_id INTEGER NOT NULL,

            cantidad REAL NOT NULL,

            merma REAL NOT NULL DEFAULT 0,

            notas TEXT,

            FOREIGN KEY(producto_terminado_id)
                REFERENCES productos_terminados(id),

            FOREIGN KEY(materia_prima_id)
                REFERENCES materias_primas(id)
        );
        
                CREATE TABLE IF NOT EXISTS ordenes_produccion(
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            producto_terminado_id INTEGER NOT NULL,

            cantidad REAL NOT NULL,

            estado TEXT NOT NULL DEFAULT 'Pendiente',

            observaciones TEXT,

            usuario TEXT,

            fecha_creacion TEXT NOT NULL
                DEFAULT CURRENT_TIMESTAMP,

            fecha_finalizacion TEXT,

            FOREIGN KEY(producto_terminado_id)
                REFERENCES productos_terminados(id)
        );
        
        CREATE TABLE IF NOT EXISTS lotes(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT NOT NULL UNIQUE,
            producto_terminado_id INTEGER NOT NULL,
            orden_produccion_id INTEGER,
            cantidad REAL NOT NULL,
            stock_disponible REAL NOT NULL,
            estado TEXT NOT NULL DEFAULT 'ACTIVO',
            observacion TEXT,
            usuario TEXT,
            fecha_creacion TEXT NOT NULL
                DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(producto_terminado_id)
                REFERENCES productos_terminados(id),
            FOREIGN KEY(orden_produccion_id)
                REFERENCES ordenes_produccion(id)
        );

        CREATE TABLE IF NOT EXISTS movimientos_lote(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lote_id INTEGER NOT NULL,
            tipo TEXT NOT NULL,
            cantidad REAL NOT NULL,
            referencia TEXT,
            observacion TEXT,
            usuario TEXT,
            fecha TEXT NOT NULL
                DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(lote_id)
                REFERENCES lotes(id)
        );
        
        CREATE TABLE IF NOT EXISTS trazabilidad(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lote_id INTEGER NOT NULL,
            producto_terminado_id INTEGER NOT NULL,
            materia_prima_id INTEGER NOT NULL,
            cantidad_consumida REAL NOT NULL,
            usuario TEXT,
            fecha TEXT NOT NULL
                DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(lote_id)
                REFERENCES lotes(id),
            FOREIGN KEY(producto_terminado_id)
                REFERENCES productos_terminados(id),
            FOREIGN KEY(materia_prima_id)
                REFERENCES materias_primas(id)
        );
        
        CREATE TABLE IF NOT EXISTS trazabilidad_ventas(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lote_id INTEGER NOT NULL,
            venta_id INTEGER NOT NULL,
            detalle_venta_id INTEGER NOT NULL,
            cliente_id INTEGER,
            cantidad REAL NOT NULL,
            fecha TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(lote_id) REFERENCES lotes(id),
            FOREIGN KEY(venta_id) REFERENCES ventas(id),
            FOREIGN KEY(detalle_venta_id) REFERENCES detalle_ventas(id)
        );

        CREATE TABLE IF NOT EXISTS clientes_licencia (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre_comercio TEXT NOT NULL,
            razon_social TEXT,
            cuit TEXT,
            contacto TEXT,
            telefono TEXT,
            email TEXT,
            fecha_alta TEXT NOT NULL,
            activo INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS instalaciones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            installation_id TEXT NOT NULL UNIQUE,

            cliente_id INTEGER NOT NULL,

            nombre_equipo TEXT,

            sistema_operativo TEXT,

            version_fusiona TEXT,

            build_fusiona TEXT,

            fecha_activacion TEXT,

            estado TEXT NOT NULL,

            FOREIGN KEY(cliente_id)
                REFERENCES clientes_licencia(id)
        );

        CREATE TABLE IF NOT EXISTS licencias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            license_id TEXT NOT NULL UNIQUE,

            installation_id TEXT NOT NULL,

            plan TEXT NOT NULL,

            estado TEXT NOT NULL,

            vigencia_desde TEXT NOT NULL,

            vigencia_hasta TEXT NOT NULL,

            fecha_emision TEXT NOT NULL,

            emitida_por TEXT NOT NULL,

            observaciones TEXT,

            signed_payload TEXT,

            firma TEXT
        );

        CREATE TABLE IF NOT EXISTS licencias_historial (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            license_id TEXT NOT NULL,

            evento TEXT NOT NULL,

            valor_anterior TEXT,

            valor_nuevo TEXT,

            usuario TEXT NOT NULL,

            fecha TEXT NOT NULL,

            observacion TEXT
        );
        
        """)

        license_cols = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(licencias)"
            ).fetchall()
        }
        for column_name in ("signed_payload", "firma"):
            if column_name not in license_cols:
                conn.execute(
                    f"ALTER TABLE licencias ADD COLUMN {column_name} TEXT"
                )

        # Ensure attended metadata columns exist so runtime ack doesn't ALTER the table
        alert_cols = [r[1] for r in conn.execute("PRAGMA table_info(stock_alerts)").fetchall()]
        if 'atendido_por' not in alert_cols:
            conn.execute("ALTER TABLE stock_alerts ADD COLUMN atendido_por INTEGER")
        if 'atendido_en' not in alert_cols:
            conn.execute("ALTER TABLE stock_alerts ADD COLUMN atendido_en TEXT")


        sales_cols = [
            r["name"]
            for r in conn.execute(
                "PRAGMA table_info(ventas)"
            ).fetchall()
        ]

        if "cliente_id" not in sales_cols:
            conn.execute(
                "ALTER TABLE ventas ADD COLUMN cliente_id INTEGER"
            )

        if "warehouse_id" not in sales_cols:
            conn.execute(
                """
                ALTER TABLE ventas
                ADD COLUMN warehouse_id INTEGER
                """
            )

        main_warehouse = conn.execute(
            """
            SELECT id
            FROM depositos
            WHERE es_principal = 1
            LIMIT 1
            """
        ).fetchone()

        if main_warehouse:
            conn.execute(
                """
                UPDATE ventas
                SET warehouse_id = ?
                WHERE warehouse_id IS NULL
                """,
                (
                    main_warehouse["id"],
                )
            )

        client_cols = [r["name"] for r in conn.execute("PRAGMA table_info(clientes)").fetchall()]
        for col, ddl in [
            ("email", "ALTER TABLE clientes ADD COLUMN email TEXT"),
            ("dni_cuit", "ALTER TABLE clientes ADD COLUMN dni_cuit TEXT"),
            ("direccion", "ALTER TABLE clientes ADD COLUMN direccion TEXT"),
            ("observaciones", "ALTER TABLE clientes ADD COLUMN observaciones TEXT"),
            ("creado_en", "ALTER TABLE clientes ADD COLUMN creado_en TEXT")
        ]:
            if col not in client_cols:
                conn.execute(ddl)
 
        provider_cols = [r["name"] for r in conn.execute("PRAGMA table_info(proveedores)").fetchall()]
        for col, ddl in [
            ("email", "ALTER TABLE proveedores ADD COLUMN email TEXT"),
            ("dni_cuit", "ALTER TABLE proveedores ADD COLUMN dni_cuit TEXT"),
            ("direccion", "ALTER TABLE proveedores ADD COLUMN direccion TEXT"),
            ("observaciones", "ALTER TABLE proveedores ADD COLUMN observaciones TEXT"),
            ("creado_en", "ALTER TABLE proveedores ADD COLUMN creado_en TEXT")
        ]:
            if col not in provider_cols:
                conn.execute(ddl)
 
        task_cols = [r["name"] for r in conn.execute("PRAGMA table_info(tareas)").fetchall()]
        if "resuelto_por" not in task_cols:
            conn.execute("ALTER TABLE tareas ADD COLUMN resuelto_por TEXT")
        if "fecha_resolucion" not in task_cols:
            conn.execute("ALTER TABLE tareas ADD COLUMN fecha_resolucion TEXT")
        lot_cols = [
            r["name"]
            for r in conn.execute(
                "PRAGMA table_info(lotes)"
            ).fetchall()
        ]

        if "stock_disponible" not in lot_cols:

            conn.execute(
                """
                ALTER TABLE lotes
                ADD COLUMN stock_disponible
                REAL NOT NULL DEFAULT 0
                """
            )

            conn.execute(
                """
                UPDATE lotes
                SET stock_disponible = cantidad
                """
            )
            
        if "estado_calidad" not in lot_cols:
            conn.execute(
                """
                ALTER TABLE lotes
                ADD COLUMN estado_calidad
                TEXT NOT NULL
                DEFAULT 'PENDIENTE'
                """
            )

        if "usuario_calidad" not in lot_cols:
            conn.execute(
                """
                ALTER TABLE lotes
                ADD COLUMN usuario_calidad
                TEXT
                """
            )

        if "fecha_calidad" not in lot_cols:
            conn.execute(
                """
                ALTER TABLE lotes
                ADD COLUMN fecha_calidad
                TEXT
                """
            )

        if "observacion_calidad" not in lot_cols:
            conn.execute(
                """
                ALTER TABLE lotes
                ADD COLUMN observacion_calidad
                TEXT
                """
            )
        
        if "motivo_calidad" not in lot_cols:
            conn.execute(
                """
                ALTER TABLE lotes
                ADD COLUMN motivo_calidad
                TEXT
                """
            )

        conn.execute(
            """
            UPDATE lotes
            SET estado_calidad='APROBADO'
            WHERE estado_calidad IS NULL
            """
        )

        unit_cols = [
            r["name"] for r in conn.execute("PRAGMA table_info(unidades)").fetchall()
        ]
        if "orden" not in unit_cols:
            conn.execute("ALTER TABLE unidades ADD COLUMN orden INTEGER NOT NULL DEFAULT 9999")
            rows = conn.execute(
                "SELECT id, nombre FROM unidades ORDER BY nombre"
            ).fetchall()
            for idx, row in enumerate(rows, start=1):
                conn.execute(
                    "UPDATE unidades SET orden = ? WHERE id = ?",
                    (idx, row["id"])
                )

        permission_cols = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(permisos_usuario)"
            ).fetchall()
        }

        permission_migrations = [
            "puede_administrar_clientes",
            "puede_administrar_proveedores",
            "puede_administrar_compras",
            "puede_administrar_cuentas_corrientes",
            "puede_administrar_depositos",
            "puede_producir"
        ]

        for permission in permission_migrations:

            if permission not in permission_cols:

                conn.execute(
                    f"""
                    ALTER TABLE permisos_usuario
                    ADD COLUMN {permission}
                    INTEGER NOT NULL DEFAULT 0
                    """
                )

        license_migrations = {
            "plan_licencia": "TEXT NOT NULL DEFAULT 'GRATUITO'",
            "licencia_estado": "TEXT NOT NULL DEFAULT 'ACTIVA'",
            "licencia_vigencia_desde": "TEXT NOT NULL DEFAULT '1970-01-01 00:00:00'",
            "licencia_vigencia_hasta": "TEXT NOT NULL DEFAULT '1970-01-01 00:00:00'"
        }

        for column_name, ddl in license_migrations.items():
            if column_name not in permission_cols:
                conn.execute(
                    f"""
                    ALTER TABLE permisos_usuario
                    ADD COLUMN {column_name} {ddl}
                    """
                )
                permission_cols.add(column_name)

        conn.execute(
            """
            UPDATE permisos_usuario
            SET
                puede_administrar_clientes =
                    CASE
                        WHEN puede_configurar = 1
                        THEN 1
                        ELSE puede_administrar_clientes
                    END,

                puede_administrar_proveedores =
                    CASE
                        WHEN puede_configurar = 1
                        THEN 1
                        ELSE puede_administrar_proveedores
                    END,

                puede_administrar_compras =
                    CASE
                        WHEN puede_configurar = 1
                        THEN 1
                        ELSE puede_administrar_compras
                    END,

                puede_administrar_cuentas_corrientes =
                    CASE
                        WHEN puede_configurar = 1
                        THEN 1
                        ELSE puede_administrar_cuentas_corrientes
                    END,

                puede_administrar_depositos =
                    CASE
                        WHEN puede_configurar = 1
                        THEN 1
                        ELSE puede_administrar_depositos
                    END,

                puede_producir =
                    CASE
                        WHEN puede_configurar = 1
                        THEN 1
                        ELSE puede_producir
                    END
            """
        )

        conn.execute(
            """
            UPDATE permisos_usuario
            SET
                plan_licencia = COALESCE(plan_licencia, 'GRATUITO'),
                licencia_estado = COALESCE(licencia_estado, 'ACTIVA'),
                licencia_vigencia_desde = COALESCE(licencia_vigencia_desde, datetime('now')),
                licencia_vigencia_hasta = COALESCE(licencia_vigencia_hasta, datetime('now', '+30 days'))
            WHERE plan_licencia IS NULL
                OR licencia_estado IS NULL
                OR licencia_vigencia_desde IS NULL
                OR licencia_vigencia_hasta IS NULL
            """
        )

        conn.execute(
            """
            UPDATE permisos_usuario
            SET
                licencia_vigencia_desde = datetime('now')
            WHERE licencia_vigencia_desde IS NULL OR licencia_vigencia_desde = '1970-01-01 00:00:00'
            """
        )

        conn.execute(
            """
            UPDATE permisos_usuario
            SET
                licencia_vigencia_hasta = datetime('now', '+30 days')
            WHERE licencia_vigencia_hasta IS NULL OR licencia_vigencia_hasta = '1970-01-01 00:00:00'
            """
        )

        product_cols = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(productos)"
            ).fetchall()
        }

        if "precio_actualizado_en" not in product_cols:
            conn.execute(
                """
                ALTER TABLE productos
                ADD COLUMN precio_actualizado_en TEXT
                """
            )

        purchase_cols = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(ordenes_compra)"
            ).fetchall()
        }

        if "warehouse_id" not in purchase_cols:

            conn.execute(
                """
                ALTER TABLE ordenes_compra
                ADD COLUMN warehouse_id INTEGER
                """
            )

        raw_purchase_cols = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(ordenes_compra_mp)"
            ).fetchall()
        }

        if "warehouse_id" not in raw_purchase_cols:

            conn.execute(
                """
                ALTER TABLE ordenes_compra_mp
                ADD COLUMN warehouse_id INTEGER
                """
            )

        main_warehouse = conn.execute(
            """
            SELECT id
            FROM depositos
            WHERE es_principal = 1
            LIMIT 1
            """
        ).fetchone()

        if main_warehouse:

            conn.execute(
                """
                UPDATE ordenes_compra
                SET warehouse_id = ?
                WHERE warehouse_id IS NULL
                """,
                (main_warehouse["id"],)
            )

            conn.execute(
                """
                UPDATE ordenes_compra_mp
                SET warehouse_id = ?
                WHERE warehouse_id IS NULL
                """,
                (main_warehouse["id"],)
            )

        finished_product_cols = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(productos_terminados)"
            ).fetchall()
        }
        if "producto_comercial_id" not in finished_product_cols:
            conn.execute(
                """
                ALTER TABLE productos_terminados
                ADD COLUMN producto_comercial_id INTEGER
                REFERENCES productos(id)
                ON DELETE SET NULL
                """
            )
        conn.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS
                ux_productos_terminados_producto_comercial
            ON productos_terminados(producto_comercial_id)
            WHERE producto_comercial_id IS NOT NULL
            """
        )

        defaults = {

            # Branding FUSIONA
            "app_name": "FUSIONA",
            "app_version": "1.1.0-beta.1",
            "app_build": "1100",
            
            "installation_id": "",
            "installation_created": "0",
            
            "app_environment": "production",

            # Configuración general
            "nombre_comercio": "Mi Comercio",
            "tema": "dark",
            "color_principal": "green",
            "fondo": "",

            "permitir_visualizar": "1",

            "com_impresora": "",
            "baud_impresora": "115200",
            "ancho_papel_impresora": "58",
            "modo_impresora": "COM",
            "impresora_windows": "",

            "com_lector_barras": "",
            "baud_lector_barras": "9600",

            "razon_social": "",
            "cuit": "",
            "domicilio_fiscal": "",
            "condicion_fiscal": "",

            "ticket_ancho_mm": "80",

            "datos_prueba_cargados": "0",

            "caja_fondo_bajo": "5000",
            "caja_resto_objetivo": "20000",

            "terminal_nombre": "CAJA-1",

            "reinicio_pendiente": "0",
        }

        for k, v in defaults.items():
            conn.execute(
                "INSERT OR IGNORE INTO configuracion(clave,valor) VALUES(?,?)",
                (k, v)
            )

        for u in ["kg", "unidad", "bandeja", "bulto", "cajón", "bolsa", "atado", "docena", "litro", "metro"]:
            conn.execute(
                "INSERT OR IGNORE INTO unidades(nombre, orden) VALUES(?, ?)",
                (u, ["kg", "unidad", "bandeja", "bulto", "cajón", "bolsa", "atado", "docena", "litro", "metro"].index(u) + 1)
            )

        # La creación del primer administrador
        # se realiza mediante First Run Setup.
        # No se crean usuarios automáticamente.
        
        conn.execute(
            """
            INSERT OR IGNORE INTO depositos(
                codigo,
                nombre,
                descripcion,
                es_principal,
                activo
            )
            VALUES(
                'PRINCIPAL',
                'Depósito Principal',
                'Depósito principal creado por migración FUSIONA 1.7',
                1,
                1
            )
            """
        )

        deposito_principal = conn.execute(
            """
            SELECT id
            FROM depositos
            WHERE codigo = 'PRINCIPAL'
            LIMIT 1
            """
        ).fetchone()

        if not deposito_principal:
            raise RuntimeError(
                "No se pudo crear u obtener el Depósito Principal."
            )

        deposito_principal_id = deposito_principal["id"]

        migration_mismatches = set()
        for table in (
            "productos",
            "materias_primas",
            "productos_terminados",
        ):
            negative = conn.execute(
                f"""
                SELECT id, stock
                FROM {table}
                WHERE stock < 0
                LIMIT 1
                """
            ).fetchone()
            if negative:
                migration_mismatches.add(
                    (table, negative["id"])
                )

        migration_entities = (
            ("productos", "producto_id"),
            ("materias_primas", "materia_prima_id"),
            ("productos_terminados", "producto_terminado_id"),
        )
        for table, warehouse_field in migration_entities:
            for entity in conn.execute(
                f"SELECT id, stock FROM {table}"
            ).fetchall():
                existing_stock = conn.execute(
                    f"""
                    SELECT
                        COUNT(*) AS records,
                        COALESCE(SUM(cantidad), 0) AS total
                    FROM stock_deposito
                    WHERE {warehouse_field} = ?
                    """,
                    (entity["id"],)
                ).fetchone()
                if existing_stock["records"] == 0:
                    continue

                if float(entity["stock"] or 0) < 0:
                    migration_mismatches.add(
                        (table, entity["id"])
                    )
                    continue

                if table == "productos_terminados":
                    mapping = conn.execute(
                        """
                        SELECT producto_comercial_id
                        FROM productos_terminados
                        WHERE id = ?
                        """,
                        (entity["id"],)
                    ).fetchone()
                    if mapping and mapping["producto_comercial_id"]:
                        canonical = conn.execute(
                            """
                            SELECT COALESCE(SUM(cantidad), 0) AS total
                            FROM stock_deposito
                            WHERE producto_id = ?
                            """,
                            (mapping["producto_comercial_id"],)
                        ).fetchone()["total"]
                        if abs(
                            float(existing_stock["total"] or 0)
                        ) >= 0.000001:
                            migration_mismatches.add(
                                (table, entity["id"])
                            )
                            continue
                    else:
                        canonical = existing_stock["total"]
                else:
                    canonical = existing_stock["total"]

                legacy = float(entity["stock"] or 0)
                warehouse = float(canonical or 0)
                if abs(legacy - warehouse) >= 0.000001:
                    migration_mismatches.add(
                        (table, entity["id"])
                    )

        conn.execute(
            """
            INSERT OR IGNORE INTO stock_deposito(
                deposito_id,
                producto_id,
                cantidad
            )
            SELECT
                ?,
                p.id,
                p.stock
            FROM productos p
            WHERE p.stock >= 0
            AND NOT EXISTS(
                SELECT 1
                FROM stock_deposito sd
                WHERE sd.producto_id = p.id
            )
            """,
            (deposito_principal_id,)
        )

        conn.execute(
            """
            INSERT OR IGNORE INTO stock_deposito(
                deposito_id,
                materia_prima_id,
                cantidad
            )
            SELECT
                ?,
                m.id,
                m.stock
            FROM materias_primas m
            WHERE m.stock >= 0
            AND NOT EXISTS(
                SELECT 1
                FROM stock_deposito sd
                WHERE sd.materia_prima_id = m.id
            )
            """,
            (deposito_principal_id,)
        )

        conn.execute(
            """
            INSERT OR IGNORE INTO stock_deposito(
                deposito_id,
                producto_terminado_id,
                cantidad
            )
            SELECT
                ?,
                pt.id,
                pt.stock
            FROM productos_terminados pt
            WHERE pt.stock >= 0
            AND pt.producto_comercial_id IS NULL
            AND NOT EXISTS(
                SELECT 1
                FROM stock_deposito sd
                WHERE sd.producto_terminado_id = pt.id
            )
            """,
            (deposito_principal_id,)
        )

        conn.execute(
            """
            INSERT INTO movimientos_deposito(
                deposito_id,
                stock_deposito_id,
                tipo,
                cantidad,
                stock_anterior,
                stock_nuevo,
                referencia,
                observacion,
                usuario
            )
            SELECT
                sd.deposito_id,
                sd.id,
                'MIGRACION_INICIAL',
                sd.cantidad,
                0,
                sd.cantidad,
                'FUSIONA_1_7',
                'Migración inicial al modelo Multi Depósito',
                'SYSTEM'
            FROM stock_deposito sd
            WHERE sd.deposito_id = ?
            AND NOT EXISTS(
                SELECT 1
                FROM movimientos_deposito md
                WHERE md.stock_deposito_id = sd.id
                AND md.tipo = 'MIGRACION_INICIAL'
                AND md.referencia = 'FUSIONA_1_7'
            )
            """,
            (deposito_principal_id,)
        )

        conn.executescript(
            """
            CREATE TRIGGER IF NOT EXISTS
                trg_stock_deposito_sync_product_insert
            AFTER INSERT ON stock_deposito
            WHEN NEW.producto_id IS NOT NULL
            BEGIN
                UPDATE productos
                SET stock = (
                    SELECT COALESCE(SUM(cantidad), 0)
                    FROM stock_deposito
                    WHERE producto_id = NEW.producto_id
                )
                WHERE id = NEW.producto_id;

                UPDATE productos_terminados
                SET stock = (
                    SELECT COALESCE(SUM(sd.cantidad), 0)
                    FROM stock_deposito sd
                    WHERE sd.producto_id = NEW.producto_id
                )
                WHERE producto_comercial_id = NEW.producto_id;
            END;

            CREATE TRIGGER IF NOT EXISTS
                trg_stock_deposito_sync_product_update
            AFTER UPDATE OF cantidad ON stock_deposito
            WHEN NEW.producto_id IS NOT NULL
            BEGIN
                UPDATE productos
                SET stock = (
                    SELECT COALESCE(SUM(cantidad), 0)
                    FROM stock_deposito
                    WHERE producto_id = NEW.producto_id
                )
                WHERE id = NEW.producto_id;

                UPDATE productos_terminados
                SET stock = (
                    SELECT COALESCE(SUM(sd.cantidad), 0)
                    FROM stock_deposito sd
                    WHERE sd.producto_id = NEW.producto_id
                )
                WHERE producto_comercial_id = NEW.producto_id;
            END;

            CREATE TRIGGER IF NOT EXISTS
                trg_stock_deposito_sync_product_delete
            AFTER DELETE ON stock_deposito
            WHEN OLD.producto_id IS NOT NULL
            BEGIN
                UPDATE productos
                SET stock = (
                    SELECT COALESCE(SUM(cantidad), 0)
                    FROM stock_deposito
                    WHERE producto_id = OLD.producto_id
                )
                WHERE id = OLD.producto_id;

                UPDATE productos_terminados
                SET stock = (
                    SELECT COALESCE(SUM(sd.cantidad), 0)
                    FROM stock_deposito sd
                    WHERE sd.producto_id = OLD.producto_id
                )
                WHERE producto_comercial_id = OLD.producto_id;
            END;

            CREATE TRIGGER IF NOT EXISTS
                trg_stock_deposito_sync_raw_material_insert
            AFTER INSERT ON stock_deposito
            WHEN NEW.materia_prima_id IS NOT NULL
            BEGIN
                UPDATE materias_primas
                SET stock = (
                    SELECT COALESCE(SUM(cantidad), 0)
                    FROM stock_deposito
                    WHERE materia_prima_id = NEW.materia_prima_id
                )
                WHERE id = NEW.materia_prima_id;
            END;

            CREATE TRIGGER IF NOT EXISTS
                trg_stock_deposito_sync_raw_material_update
            AFTER UPDATE OF cantidad ON stock_deposito
            WHEN NEW.materia_prima_id IS NOT NULL
            BEGIN
                UPDATE materias_primas
                SET stock = (
                    SELECT COALESCE(SUM(cantidad), 0)
                    FROM stock_deposito
                    WHERE materia_prima_id = NEW.materia_prima_id
                )
                WHERE id = NEW.materia_prima_id;
            END;

            CREATE TRIGGER IF NOT EXISTS
                trg_stock_deposito_sync_raw_material_delete
            AFTER DELETE ON stock_deposito
            WHEN OLD.materia_prima_id IS NOT NULL
            BEGIN
                UPDATE materias_primas
                SET stock = (
                    SELECT COALESCE(SUM(cantidad), 0)
                    FROM stock_deposito
                    WHERE materia_prima_id = OLD.materia_prima_id
                )
                WHERE id = OLD.materia_prima_id;
            END;

            CREATE TRIGGER IF NOT EXISTS
                trg_stock_deposito_sync_finished_insert
            AFTER INSERT ON stock_deposito
            WHEN NEW.producto_terminado_id IS NOT NULL
            BEGIN
                UPDATE productos_terminados
                SET stock = CASE
                    WHEN producto_comercial_id IS NOT NULL THEN (
                        SELECT COALESCE(SUM(cantidad), 0)
                        FROM stock_deposito
                        WHERE producto_id = producto_comercial_id
                    )
                    ELSE (
                        SELECT COALESCE(SUM(cantidad), 0)
                        FROM stock_deposito
                        WHERE producto_terminado_id =
                            NEW.producto_terminado_id
                    )
                END
                WHERE id = NEW.producto_terminado_id;
            END;

            CREATE TRIGGER IF NOT EXISTS
                trg_stock_deposito_sync_finished_update
            AFTER UPDATE OF cantidad ON stock_deposito
            WHEN NEW.producto_terminado_id IS NOT NULL
            BEGIN
                UPDATE productos_terminados
                SET stock = CASE
                    WHEN producto_comercial_id IS NOT NULL THEN (
                        SELECT COALESCE(SUM(cantidad), 0)
                        FROM stock_deposito
                        WHERE producto_id = producto_comercial_id
                    )
                    ELSE (
                        SELECT COALESCE(SUM(cantidad), 0)
                        FROM stock_deposito
                        WHERE producto_terminado_id =
                            NEW.producto_terminado_id
                    )
                END
                WHERE id = NEW.producto_terminado_id;
            END;

            CREATE TRIGGER IF NOT EXISTS
                trg_stock_deposito_sync_finished_delete
            AFTER DELETE ON stock_deposito
            WHEN OLD.producto_terminado_id IS NOT NULL
            BEGIN
                UPDATE productos_terminados
                SET stock = CASE
                    WHEN producto_comercial_id IS NOT NULL THEN (
                        SELECT COALESCE(SUM(cantidad), 0)
                        FROM stock_deposito
                        WHERE producto_id = producto_comercial_id
                    )
                    ELSE (
                        SELECT COALESCE(SUM(cantidad), 0)
                        FROM stock_deposito
                        WHERE producto_terminado_id =
                            OLD.producto_terminado_id
                    )
                END
                WHERE id = OLD.producto_terminado_id;
            END;

            CREATE TRIGGER IF NOT EXISTS
                trg_finished_product_sync_link
            AFTER UPDATE OF producto_comercial_id
            ON productos_terminados
            BEGIN
                UPDATE productos_terminados
                SET stock = CASE
                    WHEN NEW.producto_comercial_id IS NOT NULL THEN (
                        SELECT COALESCE(SUM(cantidad), 0)
                        FROM stock_deposito
                        WHERE producto_id = NEW.producto_comercial_id
                    )
                    ELSE (
                        SELECT COALESCE(SUM(cantidad), 0)
                        FROM stock_deposito
                        WHERE producto_terminado_id = NEW.id
                    )
                END
                WHERE id = NEW.id;
            END;

            CREATE TRIGGER IF NOT EXISTS
                trg_legacy_product_insert
            AFTER INSERT ON productos
            WHEN NEW.stock > 0
            BEGIN
                INSERT OR IGNORE INTO stock_deposito(
                    deposito_id,
                    producto_id,
                    cantidad
                )
                SELECT id, NEW.id, 0
                FROM depositos
                WHERE es_principal = 1
                AND activo = 1;

                UPDATE stock_deposito
                SET cantidad = NEW.stock,
                    modificado_en = CURRENT_TIMESTAMP
                WHERE producto_id = NEW.id
                AND deposito_id = (
                    SELECT id
                    FROM depositos
                    WHERE es_principal = 1
                    AND activo = 1
                    LIMIT 1
                )
                AND cantidad = 0;

                INSERT INTO movimientos_deposito(
                    deposito_id,
                    stock_deposito_id,
                    tipo,
                    cantidad,
                    stock_anterior,
                    stock_nuevo,
                    referencia,
                    observacion,
                    usuario
                )
                SELECT
                    sd.deposito_id,
                    sd.id,
                    'ALTA_INICIAL',
                    NEW.stock,
                    0,
                    NEW.stock,
                    'ALTA_PRODUCTO',
                    'Stock inicial en Depósito Principal',
                    'SYSTEM'
                FROM stock_deposito sd
                WHERE sd.producto_id = NEW.id
                AND sd.cantidad = NEW.stock
                AND NEW.stock > 0
                AND NOT EXISTS(
                    SELECT 1
                    FROM movimientos_deposito md
                    WHERE md.stock_deposito_id = sd.id
                    AND md.tipo = 'ALTA_INICIAL'
                    AND md.referencia = 'ALTA_PRODUCTO'
                );
            END;

            CREATE TRIGGER IF NOT EXISTS
                trg_legacy_product_update
            AFTER UPDATE OF stock ON productos
            WHEN ABS(
                NEW.stock - COALESCE(
                    (
                        SELECT SUM(cantidad)
                        FROM stock_deposito
                        WHERE producto_id = NEW.id
                    ),
                    0
                )
            ) >= 0.000001
            BEGIN
                SELECT RAISE(ABORT, 'El stock no puede ser negativo.')
                WHERE NEW.stock < 0;

                INSERT OR IGNORE INTO stock_deposito(
                    deposito_id,
                    producto_id,
                    cantidad
                )
                SELECT id, NEW.id, 0
                FROM depositos
                WHERE es_principal = 1
                AND activo = 1;

                SELECT RAISE(
                    ABORT,
                    'No hay stock suficiente en Depósito Principal.'
                )
                WHERE (
                    SELECT cantidad
                    FROM stock_deposito
                    WHERE producto_id = NEW.id
                    AND deposito_id = (
                        SELECT id
                        FROM depositos
                        WHERE es_principal = 1
                        AND activo = 1
                        LIMIT 1
                    )
                ) + NEW.stock - COALESCE(
                    (
                        SELECT SUM(cantidad)
                        FROM stock_deposito
                        WHERE producto_id = NEW.id
                    ),
                    0
                ) < 0;

                INSERT INTO movimientos_deposito(
                    deposito_id,
                    stock_deposito_id,
                    tipo,
                    cantidad,
                    stock_anterior,
                    stock_nuevo,
                    referencia,
                    observacion,
                    usuario
                )
                SELECT
                    sd.deposito_id,
                    sd.id,
                    'AJUSTE_LEGACY',
                    ABS(
                        NEW.stock - COALESCE(
                            (
                                SELECT SUM(cantidad)
                                FROM stock_deposito
                                WHERE producto_id = NEW.id
                            ),
                            0
                        )
                    ),
                    sd.cantidad,
                    sd.cantidad + NEW.stock - COALESCE(
                        (
                            SELECT SUM(cantidad)
                            FROM stock_deposito
                            WHERE producto_id = NEW.id
                        ),
                        0
                    ),
                    'LEGACY_WRITE',
                    'Ajuste heredado aplicado al Depósito Principal',
                    'SYSTEM'
                FROM stock_deposito sd
                WHERE sd.producto_id = NEW.id
                AND sd.deposito_id = (
                    SELECT id
                    FROM depositos
                    WHERE es_principal = 1
                    AND activo = 1
                    LIMIT 1
                );

                UPDATE stock_deposito
                SET cantidad = cantidad + NEW.stock - COALESCE(
                    (
                        SELECT SUM(cantidad)
                        FROM stock_deposito
                        WHERE producto_id = NEW.id
                    ),
                    0
                ),
                modificado_en = CURRENT_TIMESTAMP
                WHERE producto_id = NEW.id
                AND deposito_id = (
                    SELECT id
                    FROM depositos
                    WHERE es_principal = 1
                    AND activo = 1
                    LIMIT 1
                );
            END;

            CREATE TRIGGER IF NOT EXISTS
                trg_legacy_raw_material_insert
            AFTER INSERT ON materias_primas
            WHEN NEW.stock > 0
            BEGIN
                INSERT OR IGNORE INTO stock_deposito(
                    deposito_id,
                    materia_prima_id,
                    cantidad
                )
                SELECT id, NEW.id, 0
                FROM depositos
                WHERE es_principal = 1
                AND activo = 1;

                UPDATE stock_deposito
                SET cantidad = NEW.stock,
                    modificado_en = CURRENT_TIMESTAMP
                WHERE materia_prima_id = NEW.id
                AND deposito_id = (
                    SELECT id
                    FROM depositos
                    WHERE es_principal = 1
                    AND activo = 1
                    LIMIT 1
                )
                AND cantidad = 0;

                INSERT INTO movimientos_deposito(
                    deposito_id,
                    stock_deposito_id,
                    tipo,
                    cantidad,
                    stock_anterior,
                    stock_nuevo,
                    referencia,
                    observacion,
                    usuario
                )
                SELECT
                    sd.deposito_id,
                    sd.id,
                    'ALTA_INICIAL',
                    NEW.stock,
                    0,
                    NEW.stock,
                    'ALTA_MATERIA_PRIMA',
                    'Stock inicial en Depósito Principal',
                    'SYSTEM'
                FROM stock_deposito sd
                WHERE sd.materia_prima_id = NEW.id
                AND sd.cantidad = NEW.stock
                AND NEW.stock > 0
                AND NOT EXISTS(
                    SELECT 1
                    FROM movimientos_deposito md
                    WHERE md.stock_deposito_id = sd.id
                    AND md.tipo = 'ALTA_INICIAL'
                    AND md.referencia = 'ALTA_MATERIA_PRIMA'
                );
            END;

            CREATE TRIGGER IF NOT EXISTS
                trg_legacy_raw_material_update
            AFTER UPDATE OF stock ON materias_primas
            WHEN ABS(
                NEW.stock - COALESCE(
                    (
                        SELECT SUM(cantidad)
                        FROM stock_deposito
                        WHERE materia_prima_id = NEW.id
                    ),
                    0
                )
            ) >= 0.000001
            BEGIN
                SELECT RAISE(ABORT, 'El stock no puede ser negativo.')
                WHERE NEW.stock < 0;

                INSERT OR IGNORE INTO stock_deposito(
                    deposito_id,
                    materia_prima_id,
                    cantidad
                )
                SELECT id, NEW.id, 0
                FROM depositos
                WHERE es_principal = 1
                AND activo = 1;

                SELECT RAISE(
                    ABORT,
                    'No hay stock suficiente en Depósito Principal.'
                )
                WHERE (
                    SELECT cantidad
                    FROM stock_deposito
                    WHERE materia_prima_id = NEW.id
                    AND deposito_id = (
                        SELECT id
                        FROM depositos
                        WHERE es_principal = 1
                        AND activo = 1
                        LIMIT 1
                    )
                ) + NEW.stock - COALESCE(
                    (
                        SELECT SUM(cantidad)
                        FROM stock_deposito
                        WHERE materia_prima_id = NEW.id
                    ),
                    0
                ) < 0;

                INSERT INTO movimientos_deposito(
                    deposito_id,
                    stock_deposito_id,
                    tipo,
                    cantidad,
                    stock_anterior,
                    stock_nuevo,
                    referencia,
                    observacion,
                    usuario
                )
                SELECT
                    sd.deposito_id,
                    sd.id,
                    'AJUSTE_LEGACY',
                    ABS(
                        NEW.stock - COALESCE(
                            (
                                SELECT SUM(cantidad)
                                FROM stock_deposito
                                WHERE materia_prima_id = NEW.id
                            ),
                            0
                        )
                    ),
                    sd.cantidad,
                    sd.cantidad + NEW.stock - COALESCE(
                        (
                            SELECT SUM(cantidad)
                            FROM stock_deposito
                            WHERE materia_prima_id = NEW.id
                        ),
                        0
                    ),
                    'LEGACY_WRITE',
                    'Ajuste heredado aplicado al Depósito Principal',
                    'SYSTEM'
                FROM stock_deposito sd
                WHERE sd.materia_prima_id = NEW.id
                AND sd.deposito_id = (
                    SELECT id
                    FROM depositos
                    WHERE es_principal = 1
                    AND activo = 1
                    LIMIT 1
                );

                UPDATE stock_deposito
                SET cantidad = cantidad + NEW.stock - COALESCE(
                    (
                        SELECT SUM(cantidad)
                        FROM stock_deposito
                        WHERE materia_prima_id = NEW.id
                    ),
                    0
                ),
                modificado_en = CURRENT_TIMESTAMP
                WHERE materia_prima_id = NEW.id
                AND deposito_id = (
                    SELECT id
                    FROM depositos
                    WHERE es_principal = 1
                    AND activo = 1
                    LIMIT 1
                );
            END;

            CREATE TRIGGER IF NOT EXISTS
                trg_legacy_finished_product_insert
            AFTER INSERT ON productos_terminados
            WHEN NEW.stock > 0
            BEGIN
                INSERT OR IGNORE INTO stock_deposito(
                    deposito_id,
                    producto_terminado_id,
                    cantidad
                )
                SELECT id, NEW.id, 0
                FROM depositos
                WHERE es_principal = 1
                AND activo = 1;

                UPDATE stock_deposito
                SET cantidad = NEW.stock,
                    modificado_en = CURRENT_TIMESTAMP
                WHERE producto_terminado_id = NEW.id
                AND deposito_id = (
                    SELECT id
                    FROM depositos
                    WHERE es_principal = 1
                    AND activo = 1
                    LIMIT 1
                )
                AND cantidad = 0;

                INSERT INTO movimientos_deposito(
                    deposito_id,
                    stock_deposito_id,
                    tipo,
                    cantidad,
                    stock_anterior,
                    stock_nuevo,
                    referencia,
                    observacion,
                    usuario
                )
                SELECT
                    sd.deposito_id,
                    sd.id,
                    'ALTA_INICIAL',
                    NEW.stock,
                    0,
                    NEW.stock,
                    'ALTA_PRODUCTO_TERMINADO',
                    'Stock inicial en Depósito Principal',
                    'SYSTEM'
                FROM stock_deposito sd
                WHERE sd.producto_terminado_id = NEW.id
                AND sd.cantidad = NEW.stock
                AND NEW.stock > 0
                AND NOT EXISTS(
                    SELECT 1
                    FROM movimientos_deposito md
                    WHERE md.stock_deposito_id = sd.id
                    AND md.tipo = 'ALTA_INICIAL'
                    AND md.referencia = 'ALTA_PRODUCTO_TERMINADO'
                );
            END;

            CREATE TRIGGER IF NOT EXISTS
                trg_legacy_finished_product_update
            AFTER UPDATE OF stock ON productos_terminados
            WHEN NEW.producto_comercial_id IS NULL
            AND ABS(
                NEW.stock - COALESCE(
                    (
                        SELECT SUM(cantidad)
                        FROM stock_deposito
                        WHERE producto_terminado_id = NEW.id
                    ),
                    0
                )
            ) >= 0.000001
            BEGIN
                SELECT RAISE(ABORT, 'El stock no puede ser negativo.')
                WHERE NEW.stock < 0;

                INSERT OR IGNORE INTO stock_deposito(
                    deposito_id,
                    producto_terminado_id,
                    cantidad
                )
                SELECT id, NEW.id, 0
                FROM depositos
                WHERE es_principal = 1
                AND activo = 1;

                SELECT RAISE(
                    ABORT,
                    'No hay stock suficiente en Depósito Principal.'
                )
                WHERE (
                    SELECT cantidad
                    FROM stock_deposito
                    WHERE producto_terminado_id = NEW.id
                    AND deposito_id = (
                        SELECT id
                        FROM depositos
                        WHERE es_principal = 1
                        AND activo = 1
                        LIMIT 1
                    )
                ) + NEW.stock - COALESCE(
                    (
                        SELECT SUM(cantidad)
                        FROM stock_deposito
                        WHERE producto_terminado_id = NEW.id
                    ),
                    0
                ) < 0;

                INSERT INTO movimientos_deposito(
                    deposito_id,
                    stock_deposito_id,
                    tipo,
                    cantidad,
                    stock_anterior,
                    stock_nuevo,
                    referencia,
                    observacion,
                    usuario
                )
                SELECT
                    sd.deposito_id,
                    sd.id,
                    'AJUSTE_LEGACY',
                    ABS(
                        NEW.stock - COALESCE(
                            (
                                SELECT SUM(cantidad)
                                FROM stock_deposito
                                WHERE producto_terminado_id = NEW.id
                            ),
                            0
                        )
                    ),
                    sd.cantidad,
                    sd.cantidad + NEW.stock - COALESCE(
                        (
                            SELECT SUM(cantidad)
                            FROM stock_deposito
                            WHERE producto_terminado_id = NEW.id
                        ),
                        0
                    ),
                    'LEGACY_WRITE',
                    'Ajuste heredado aplicado al Depósito Principal',
                    'SYSTEM'
                FROM stock_deposito sd
                WHERE sd.producto_terminado_id = NEW.id
                AND sd.deposito_id = (
                    SELECT id
                    FROM depositos
                    WHERE es_principal = 1
                    AND activo = 1
                    LIMIT 1
                );

                UPDATE stock_deposito
                SET cantidad = cantidad + NEW.stock - COALESCE(
                    (
                        SELECT SUM(cantidad)
                        FROM stock_deposito
                        WHERE producto_terminado_id = NEW.id
                    ),
                    0
                ),
                modificado_en = CURRENT_TIMESTAMP
                WHERE producto_terminado_id = NEW.id
                AND deposito_id = (
                    SELECT id
                    FROM depositos
                    WHERE es_principal = 1
                    AND activo = 1
                    LIMIT 1
                );
            END;

            CREATE TRIGGER IF NOT EXISTS
                trg_legacy_linked_finished_product_update
            AFTER UPDATE OF stock ON productos_terminados
            WHEN NEW.producto_comercial_id IS NOT NULL
            AND ABS(
                NEW.stock - COALESCE(
                    (
                        SELECT SUM(cantidad)
                        FROM stock_deposito
                        WHERE producto_id =
                            NEW.producto_comercial_id
                    ),
                    0
                )
            ) >= 0.000001
            BEGIN
                UPDATE productos
                SET stock = NEW.stock
                WHERE id = NEW.producto_comercial_id;
            END;
            """
        )

        for table, column in (
            ("productos", "producto_id"),
            ("materias_primas", "materia_prima_id"),
            ("productos_terminados", "producto_terminado_id"),
        ):
            for entity in conn.execute(
                f"SELECT id FROM {table}"
            ).fetchall():
                if (table, entity["id"]) in migration_mismatches:
                    continue

                if (
                    table == "productos_terminados"
                ):
                    mapping = conn.execute(
                        """
                        SELECT producto_comercial_id
                        FROM productos_terminados
                        WHERE id = ?
                        """,
                        (entity["id"],)
                    ).fetchone()
                    if (
                        mapping
                        and mapping["producto_comercial_id"]
                    ):
                        total = conn.execute(
                            """
                            SELECT COALESCE(SUM(cantidad), 0) AS total
                            FROM stock_deposito
                            WHERE producto_id = ?
                            """,
                            (mapping["producto_comercial_id"],)
                        ).fetchone()["total"]
                    else:
                        total = conn.execute(
                            f"""
                            SELECT COALESCE(SUM(cantidad), 0) AS total
                            FROM stock_deposito
                            WHERE {column} = ?
                            """,
                            (entity["id"],)
                        ).fetchone()["total"]
                else:
                    total = conn.execute(
                        f"""
                        SELECT COALESCE(SUM(cantidad), 0) AS total
                        FROM stock_deposito
                        WHERE {column} = ?
                        """,
                        (entity["id"],)
                    ).fetchone()["total"]

                conn.execute(
                    f"UPDATE {table} SET stock = ? WHERE id = ?",
                    (total, entity["id"])
                )


def get_open_cash_session():
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM caja_sesiones WHERE estado='abierta' ORDER BY id DESC LIMIT 1"
        ).fetchone()
