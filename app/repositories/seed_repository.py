from app.database import get_connection


class SeedRepository:

    @staticmethod
    def seed_products():

        products = [
            ("0001", "100000000001", "Papa blanca", "kg", 900, 1200, 25, 5, 1),
            ("0002", "100000000002", "Tomate redondo", "kg", 1800, 2500, 18, 5, 1),
            ("0003", "100000000003", "Cebolla", "kg", 800, 1100, 30, 5, 1),
            ("0004", "100000000004", "Banana", "kg", 1600, 2200, 15, 5, 1),
            ("0005", "100000000005", "Manzana roja", "kg", 2100, 2800, 20, 5, 1),
            ("0006", "100000000006", "Lechuga", "unidad", 1000, 1500, 12, 3, 1),
            ("0007", "100000000007", "Huevos x12", "docena", 3500, 4500, 10, 3, 1),
            ("0008", None, "Limón", "kg", 1400, 1900, 14, 4, 1),
            ("0009", "100000000009", "Morrón rojo", "kg", 3200, 4200, 2, 5, 1),
            ("0010", "100000000010", "Zanahoria", "kg", 1000, 1400, 0, 5, 1),
            ("0011", "100000000011", "Frutilla bandeja", "bandeja", 2500, 3500, 8, 2, 1),
            ("0012", "100000000012", "Producto desactivado prueba", "unidad", 500, 800, 6, 2, 0),
        ]

        with get_connection() as conn:

            for (
                code,
                barcode,
                name,
                unit,
                buy,
                sell,
                stock,
                minimum,
                active
            ) in products:

                exists = conn.execute(
                    """
                    SELECT id
                    FROM productos
                    WHERE codigo = ?
                    OR (? IS NOT NULL AND codigo_barras = ?)
                    """,
                    (
                        code,
                        barcode,
                        barcode
                    )
                ).fetchone()

                if not exists:

                    conn.execute(
                        """
                        INSERT INTO productos(
                            codigo,
                            codigo_barras,
                            nombre,
                            descripcion,
                            unidad,
                            precio_compra,
                            precio_venta,
                            stock,
                            stock_minimo,
                            notas,
                            activo
                        )
                        VALUES(?,?,?,?,?,?,?,?,?,?,?)
                        """,
                        (
                            code,
                            barcode,
                            name,
                            "DATO DE PRUEBA",
                            unit,
                            buy,
                            sell,
                            stock,
                            minimum,
                            "Producto cargado automáticamente para pruebas",
                            active
                        )
                    )

    @staticmethod
    def seed_clients():

        clients = [
            (
                "María López",
                "11-5555-1020",
                "maria.lopez@example.com",
                "30111222",
                "Av. Mitre 1250",
                "CLIENTE DE PRUEBA"
            ),
            (
                "Carlos Benítez",
                "11-5555-2030",
                "carlos.benitez@example.com",
                "27999888",
                "Calle 14 N° 845",
                "CLIENTE DE PRUEBA"
            ),
            (
                "Almacén El Puente",
                "11-5555-8877",
                "compras@elpuente.example.com",
                "30-71234567-8",
                "Ruta 2 Km 34",
                "CLIENTE DE PRUEBA"
            ),
        ]

        with get_connection() as conn:

            for (
                name,
                phone,
                email,
                doc,
                address,
                note
            ) in clients:

                exists = conn.execute(
                    """
                    SELECT id
                    FROM clientes
                    WHERE nombre = ?
                    AND observaciones = 'CLIENTE DE PRUEBA'
                    """,
                    (name,)
                ).fetchone()

                if not exists:

                    conn.execute(
                        """
                        INSERT INTO clientes(
                            nombre,
                            telefono,
                            email,
                            dni_cuit,
                            direccion,
                            observaciones,
                            activo
                        )
                        VALUES(?,?,?,?,?,?,1)
                        """,
                        (
                            name,
                            phone,
                            email,
                            doc,
                            address,
                            note
                        )
                    )

    @staticmethod
    def seed_providers():

        providers = [
            (
                "Distribuidora La Huerta",
                "11-5555-7788",
                "ventas@lahuerta.example.com",
                "30-33445566-3",
                "Ruta 5 Km 12",
                "PROVEEDOR DE PRUEBA"
            ),
            (
                "Mayorista El Mercado",
                "11-5555-9911",
                "contacto@elmercado.example.com",
                "30-55667788-4",
                "Av. Santa Fe 2040",
                "PROVEEDOR DE PRUEBA"
            ),
        ]

        with get_connection() as conn:

            for (
                name,
                phone,
                email,
                cuit,
                address,
                note
            ) in providers:

                exists = conn.execute(
                    """
                    SELECT id
                    FROM proveedores
                    WHERE nombre = ?
                    AND observaciones = 'PROVEEDOR DE PRUEBA'
                    """,
                    (name,)
                ).fetchone()

                if not exists:

                    conn.execute(
                        """
                        INSERT INTO proveedores(
                            nombre,
                            telefono,
                            email,
                            cuit,
                            direccion,
                            observaciones,
                            activo
                        )
                        VALUES(?,?,?,?,?,?,1)
                        """,
                        (
                            name,
                            phone,
                            email,
                            cuit,
                            address,
                            note
                        )
                    )
        
    @staticmethod
    def delete_test_data():
        with get_connection() as conn:
            conn.execute(
                """
                DELETE FROM productos
                WHERE descripcion='DATO DE PRUEBA'
                """
            )
            conn.execute(
                """
                DELETE FROM clientes
                WHERE observaciones='CLIENTE DE PRUEBA'
                """
            )
            conn.execute(
                """
                DELETE FROM proveedores
                WHERE observaciones='PROVEEDOR DE PRUEBA'
                """
            )


    @staticmethod
    def reset_business_data():
        operational_tables = [
            # Trazabilidad
            "trazabilidad_ventas",
            "trazabilidad",

            # Lotes
            "movimientos_lote",
            "lotes",

            # Producción
            "ordenes_produccion",
            "bom",
            "movimientos_producto_terminado",
            "productos_terminados",

            # Multi depósito
            "movimientos_deposito",
            "stock_deposito",

            # Compras industriales
            "recepciones_mp",
            "detalle_orden_compra_mp",
            "ordenes_compra_mp",

            # Materias primas
            "movimientos_materia_prima",
            "materias_primas",

            # Cuenta corriente
            "movimientos_cuenta_corriente",
            "cuentas_corrientes",

            # Ventas
            "tickets_emitidos",
            "pagos_venta",
            "detalle_ventas",
            "ventas",

            # Compras comerciales
            "detalle_recepciones_compra",
            "recepciones_compra",
            "detalle_orden_compra",
            "auditoria_compras",
            "ordenes_compra",

            # Stock
            "stock_alerts",
            "stock_config",

            # Catálogos comerciales
            "productos",
            "clientes",
            "proveedores",

            # Sesiones temporales
            "ventas_suspendidas",
            "recuperacion_sesion",

            # Caja
            "movimientos_caja",
            "caja_sesiones",

            # Operación
            "tareas",

            # Categorías/pruebas
            "categorias",

            # Auditoría
            "auditoria",

            # FIRST RUN
            "permisos_usuario",
            "usuarios",
        ]

        with get_connection() as conn:

            conn.execute("PRAGMA foreign_keys = OFF")

            for table in operational_tables:
                conn.execute(f"DELETE FROM {table}")

            placeholders = ",".join(
                "?" for _ in operational_tables
            )

            conn.execute(
                f"""
                DELETE FROM sqlite_sequence
                WHERE name IN ({placeholders})
                """,
                operational_tables
            )

            # Configuración neutral de distribución
            conn.execute("""
                UPDATE configuracion
                SET valor='Mi Comercio'
                WHERE clave='nombre_comercio'
            """)

            conn.execute("""
                UPDATE configuracion
                SET valor=''
                WHERE clave IN (
                    'razon_social',
                    'cuit',
                    'domicilio_fiscal',
                    'condicion_fiscal'
                )
            """)

            conn.execute("""
                UPDATE configuracion
                SET valor='0'
                WHERE clave='datos_prueba_cargados'
            """)

            conn.execute("""
                UPDATE configuracion
                SET valor='production'
                WHERE clave='app_environment'
            """)

            conn.execute("PRAGMA foreign_keys = ON")
