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

        CREATE TABLE IF NOT EXISTS permisos_usuario(
            usuario_id INTEGER PRIMARY KEY,
            puede_configurar INTEGER NOT NULL DEFAULT 0,
            puede_editar_productos INTEGER NOT NULL DEFAULT 0,
            puede_editar_stock INTEGER NOT NULL DEFAULT 0,
            puede_ver_movimientos INTEGER NOT NULL DEFAULT 0,
            puede_abrir_cerrar_caja INTEGER NOT NULL DEFAULT 0,
            puede_registrar_egresos INTEGER NOT NULL DEFAULT 0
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
            activo INTEGER NOT NULL DEFAULT 1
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

            creado_en TEXT NOT NULL
                DEFAULT CURRENT_TIMESTAMP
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

        
        """)

        # Ensure attended metadata columns exist so runtime ack doesn't ALTER the table
        alert_cols = [r[1] for r in conn.execute("PRAGMA table_info(stock_alerts)").fetchall()]
        if 'atendido_por' not in alert_cols:
            conn.execute("ALTER TABLE stock_alerts ADD COLUMN atendido_por INTEGER")
        if 'atendido_en' not in alert_cols:
            conn.execute("ALTER TABLE stock_alerts ADD COLUMN atendido_en TEXT")


        sales_cols = [r["name"] for r in conn.execute("PRAGMA table_info(ventas)").fetchall()]
        if "cliente_id" not in sales_cols:
            conn.execute("ALTER TABLE ventas ADD COLUMN cliente_id INTEGER")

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

        defaults = {

            # Branding FUSIONA
            "app_name": "FUSIONA",
            "app_version": "1.0.0",
            "app_build": "1000",
            
            "app_environment": "development",

            # Configuración general
            "nombre_comercio": "Mi Comercio",
            "tema": "dark",
            "color_principal": "green",
            "fondo": "",

            "permitir_visualizar": "1",

            "codigo_interno_longitud": "4",
            "codigo_interno_numerico": "1",
            "codigo_barras_longitud": "0",

            "com_impresora": "",
            "baud_impresora": "115200",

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
            conn.execute("INSERT OR IGNORE INTO unidades(nombre) VALUES(?)", (u,))

        # La creación del primer administrador
        # se realiza mediante First Run Setup.
        # No se crean usuarios automáticamente.



def get_open_cash_session():
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM caja_sesiones WHERE estado='abierta' ORDER BY id DESC LIMIT 1"
        ).fetchone()


