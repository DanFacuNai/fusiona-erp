import math

from app.database import get_connection
from app.repositories.audit_repository import AuditRepository


class WarehouseRepository:
    ENTITY_FIELDS = {
        "PRODUCT": "producto_id",
        "RAW_MATERIAL": "materia_prima_id",
        "FINISHED_PRODUCT": "producto_terminado_id",
    }

    @staticmethod
    def _normalize_entity_type(entity_type):
        value = str(entity_type or "").strip().upper()

        aliases = {
            "PRODUCT": "PRODUCT",
            "PRODUCTO": "PRODUCT",
            "RAW_MATERIAL": "RAW_MATERIAL",
            "MATERIA_PRIMA": "RAW_MATERIAL",
            "FINISHED_PRODUCT": "FINISHED_PRODUCT",
            "PRODUCTO_TERMINADO": "FINISHED_PRODUCT",
        }

        normalized = aliases.get(value)

        if not normalized:
            raise ValueError(
                f"Tipo de entidad de stock no válido: {entity_type}"
            )

        return normalized

    @staticmethod
    def _entity_field(entity_type):
        normalized = WarehouseRepository._normalize_entity_type(
            entity_type
        )
        return WarehouseRepository.ENTITY_FIELDS[normalized]

    @staticmethod
    def _validate_positive_quantity(quantity):
        value = float(quantity)

        if not math.isfinite(value) or value <= 0:
            raise ValueError(
                "La cantidad debe ser un número finito mayor que cero."
            )

        return value

    @staticmethod
    def _validate_non_negative_quantity(quantity):
        value = float(quantity)

        if not math.isfinite(value) or value < 0:
            raise ValueError(
                "La cantidad debe ser un número finito no negativo."
            )

        return value

    @staticmethod
    def get_all():
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    id,
                    codigo,
                    nombre,
                    descripcion,
                    es_principal,
                    activo,
                    creado_en
                FROM depositos
                ORDER BY
                    es_principal DESC,
                    nombre
                """
            ).fetchall()

            return [dict(row) for row in rows]

    @staticmethod
    def get_active():
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    id,
                    codigo,
                    nombre,
                    descripcion,
                    es_principal,
                    activo,
                    creado_en
                FROM depositos
                WHERE activo = 1
                ORDER BY
                    es_principal DESC,
                    nombre
                """
            ).fetchall()

            return [dict(row) for row in rows]

    @staticmethod
    def get_by_id(warehouse_id):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT
                    id,
                    codigo,
                    nombre,
                    descripcion,
                    es_principal,
                    activo,
                    creado_en
                FROM depositos
                WHERE id = ?
                """,
                (warehouse_id,)
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def get_by_code(code):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT
                    id,
                    codigo,
                    nombre,
                    descripcion,
                    es_principal,
                    activo,
                    creado_en
                FROM depositos
                WHERE codigo = ?
                """,
                (str(code).strip(),)
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def get_main():
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT
                    id,
                    codigo,
                    nombre,
                    descripcion,
                    es_principal,
                    activo,
                    creado_en
                FROM depositos
                WHERE es_principal = 1
                ORDER BY id
                LIMIT 1
                """
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def get_main_tx(conn):
        row = conn.execute(
            """
            SELECT
                id,
                codigo,
                nombre,
                descripcion,
                es_principal,
                activo
            FROM depositos
            WHERE es_principal = 1
            ORDER BY id
            LIMIT 1
            """
        ).fetchone()

        if not row or not row["activo"]:
            raise RuntimeError(
                "No existe un depósito principal activo."
            )

        return row

    @staticmethod
    def create(
        code,
        name,
        description="",
        is_main=False,
        active=True
    ):
        code = str(code or "").strip()
        name = str(name or "").strip()

        if not code:
            raise ValueError(
                "El código del depósito es obligatorio."
            )

        if not name:
            raise ValueError(
                "El nombre del depósito es obligatorio."
            )

        with get_connection() as conn:
            if is_main:
                conn.execute(
                    """
                    UPDATE depositos
                    SET es_principal = 0
                    WHERE es_principal = 1
                    """
                )

            cur = conn.execute(
                """
                INSERT INTO depositos(
                    codigo,
                    nombre,
                    descripcion,
                    es_principal,
                    activo
                )
                VALUES(?,?,?,?,?)
                """,
                (
                    code,
                    name,
                    description,
                    1 if is_main else 0,
                    1 if active else 0,
                )
            )

            return cur.lastrowid

    @staticmethod
    def set_active(warehouse_id, active):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT
                    id,
                    es_principal
                FROM depositos
                WHERE id = ?
                """,
                (warehouse_id,)
            ).fetchone()

            if not row:
                raise ValueError(
                    "El depósito no existe."
                )

            if row["es_principal"] and not active:
                raise ValueError(
                    "No se puede desactivar el depósito principal."
                )

            if not active:
                stock = conn.execute(
                    """
                    SELECT 1
                    FROM stock_deposito
                    WHERE deposito_id = ?
                    AND cantidad > 0
                    LIMIT 1
                    """,
                    (warehouse_id,)
                ).fetchone()
                if stock:
                    raise ValueError(
                        "No se puede desactivar un depósito con "
                        "existencias. Transfiera el stock antes."
                    )

            conn.execute(
                """
                UPDATE depositos
                SET activo = ?
                WHERE id = ?
                """,
                (
                    1 if active else 0,
                    warehouse_id,
                )
            )

    @staticmethod
    def set_main(warehouse_id):
        with get_connection() as conn:
            warehouse = conn.execute(
                """
                SELECT
                    id,
                    activo
                FROM depositos
                WHERE id = ?
                """,
                (warehouse_id,)
            ).fetchone()

            if not warehouse:
                raise ValueError(
                    "El depósito no existe."
                )

            if not warehouse["activo"]:
                raise ValueError(
                    "Un depósito inactivo no puede ser principal."
                )

            conn.execute(
                """
                UPDATE depositos
                SET es_principal = 0
                WHERE es_principal = 1
                """
            )

            conn.execute(
                """
                UPDATE depositos
                SET es_principal = 1
                WHERE id = ?
                """,
                (warehouse_id,)
            )

    @staticmethod
    def get_stock_record(
        warehouse_id,
        entity_type,
        entity_id
    ):
        normalized = (
            WarehouseRepository
            ._normalize_entity_type(entity_type)
        )

        if normalized == "FINISHED_PRODUCT":
            with get_connection() as conn:
                linked_product = conn.execute(
                    """
                    SELECT producto_comercial_id
                    FROM productos_terminados
                    WHERE id = ?
                    """,
                    (entity_id,)
                ).fetchone()

                if (
                    linked_product
                    and linked_product["producto_comercial_id"]
                ):
                    return WarehouseRepository.get_stock_record(
                        warehouse_id,
                        "PRODUCT",
                        linked_product["producto_comercial_id"]
                    )

        field = WarehouseRepository._entity_field(
            normalized
        )

        with get_connection() as conn:
            row = conn.execute(
                f"""
                SELECT
                    id,
                    deposito_id,
                    producto_id,
                    materia_prima_id,
                    producto_terminado_id,
                    cantidad,
                    modificado_en
                FROM stock_deposito
                WHERE deposito_id = ?
                AND {field} = ?
                """,
                (
                    warehouse_id,
                    entity_id,
                )
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def get_stock(
        warehouse_id,
        entity_type,
        entity_id
    ):
        record = WarehouseRepository.get_stock_record(
            warehouse_id,
            entity_type,
            entity_id
        )

        if not record:
            return 0.0

        return float(record["cantidad"])

    @staticmethod
    def get_entity_total_stock(
        entity_type,
        entity_id
    ):
        normalized = (
            WarehouseRepository
            ._normalize_entity_type(entity_type)
        )

        if normalized == "FINISHED_PRODUCT":
            with get_connection() as conn:
                linked_product = conn.execute(
                    """
                    SELECT producto_comercial_id
                    FROM productos_terminados
                    WHERE id = ?
                    """,
                    (entity_id,)
                ).fetchone()

                if (
                    linked_product
                    and linked_product["producto_comercial_id"]
                ):
                    normalized = "PRODUCT"
                    entity_id = linked_product[
                        "producto_comercial_id"
                    ]

        field = WarehouseRepository._entity_field(
            normalized
        )

        with get_connection() as conn:
            row = conn.execute(
                f"""
                SELECT
                    COALESCE(SUM(sd.cantidad), 0) AS total
                FROM stock_deposito sd
                WHERE sd.{field} = ?
                """,
                (entity_id,)
            ).fetchone()

            return float(row["total"] or 0)

    @staticmethod
    def get_warehouse_stock(warehouse_id):
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    sd.id,
                    sd.deposito_id,
                    sd.producto_id,
                    sd.materia_prima_id,
                    sd.producto_terminado_id,
                    sd.cantidad,
                    sd.modificado_en,

                    CASE
                        WHEN sd.producto_id IS NOT NULL
                            THEN 'PRODUCT'
                        WHEN sd.materia_prima_id IS NOT NULL
                            THEN 'RAW_MATERIAL'
                        WHEN sd.producto_terminado_id IS NOT NULL
                            THEN 'FINISHED_PRODUCT'
                    END AS entity_type,

                    COALESCE(
                        p.nombre,
                        mp.nombre,
                        pt.nombre
                    ) AS entity_name,

                    COALESCE(
                        p.unidad,
                        mp.unidad,
                        pt.unidad
                    ) AS unit

                FROM stock_deposito sd

                LEFT JOIN productos p
                    ON p.id = sd.producto_id

                LEFT JOIN materias_primas mp
                    ON mp.id = sd.materia_prima_id

                LEFT JOIN productos_terminados pt
                    ON pt.id = sd.producto_terminado_id

                WHERE sd.deposito_id = ?
                AND (
                    sd.producto_terminado_id IS NULL
                    OR pt.producto_comercial_id IS NULL
                )

                ORDER BY
                    entity_type,
                    entity_name
                """,
                (warehouse_id,)
            ).fetchall()

            return [dict(row) for row in rows]

    @staticmethod
    def get_entity_catalog(entity_type):
        normalized = (
            WarehouseRepository
            ._normalize_entity_type(entity_type)
        )
        config = {
            "PRODUCT": (
                "productos",
                "id",
                "nombre",
            ),
            "RAW_MATERIAL": (
                "materias_primas",
                "id",
                "nombre",
            ),
            "FINISHED_PRODUCT": (
                "productos_terminados",
                "id",
                "nombre",
            ),
        }
        table, id_column, name_column = config[normalized]
        extra_filter = (
            "AND producto_comercial_id IS NULL"
            if normalized == "FINISHED_PRODUCT"
            else ""
        )

        with get_connection() as conn:
            rows = conn.execute(
                f"""
                SELECT
                    {id_column} AS id,
                    {name_column} AS nombre,
                    unidad
                FROM {table}
                WHERE activo = 1
                {extra_filter}
                ORDER BY nombre
                """
            ).fetchall()

            return [dict(row) for row in rows]

    @staticmethod
    def get_movements(
        warehouse_id=None,
        stock_record_id=None,
        limit=200
    ):
        clauses = []
        params = []

        if warehouse_id is not None:
            clauses.append(
                "md.deposito_id = ?"
            )
            params.append(warehouse_id)

        if stock_record_id is not None:
            clauses.append(
                "md.stock_deposito_id = ?"
            )
            params.append(stock_record_id)

        where = ""

        if clauses:
            where = "WHERE " + " AND ".join(clauses)

        safe_limit = max(
            1,
            min(int(limit), 1000)
        )

        with get_connection() as conn:
            rows = conn.execute(
                f"""
                SELECT
                    md.id,
                    md.deposito_id,
                    md.stock_deposito_id,
                    md.tipo,
                    md.cantidad,
                    md.stock_anterior,
                    md.stock_nuevo,
                    md.deposito_origen_id,
                    md.deposito_destino_id,
                    md.referencia,
                    md.observacion,
                    md.usuario,
                    md.fecha,
                    d.nombre AS deposito,
                    dorigen.nombre AS deposito_origen,
                    ddestino.nombre AS deposito_destino

                FROM movimientos_deposito md

                INNER JOIN depositos d
                    ON d.id = md.deposito_id

                LEFT JOIN depositos dorigen
                    ON dorigen.id = md.deposito_origen_id

                LEFT JOIN depositos ddestino
                    ON ddestino.id = md.deposito_destino_id

                {where}

                ORDER BY
                    md.id DESC

                LIMIT ?
                """,
                (*params, safe_limit)
            ).fetchall()

            return [dict(row) for row in rows]

    @staticmethod
    def _get_warehouse_tx(conn, warehouse_id):
        return conn.execute(
            """
            SELECT
                id,
                codigo,
                nombre,
                descripcion,
                es_principal,
                activo
            FROM depositos
            WHERE id = ?
            """,
            (warehouse_id,)
        ).fetchone()

    @staticmethod
    def _ensure_active_warehouse_tx(
        conn,
        warehouse_id
    ):
        warehouse = (
            WarehouseRepository._get_warehouse_tx(
                conn,
                warehouse_id
            )
        )

        if not warehouse:
            raise ValueError(
                "El depósito no existe."
            )

        if not warehouse["activo"]:
            raise ValueError(
                "El depósito está inactivo."
            )

        return warehouse

    @staticmethod
    def _entity_exists_tx(
        conn,
        entity_type,
        entity_id
    ):
        normalized = (
            WarehouseRepository
            ._normalize_entity_type(entity_type)
        )

        tables = {
            "PRODUCT": "productos",
            "RAW_MATERIAL": "materias_primas",
            "FINISHED_PRODUCT": "productos_terminados",
        }

        table = tables[normalized]

        row = conn.execute(
            f"""
            SELECT id
            FROM {table}
            WHERE id = ?
            """,
            (entity_id,)
        ).fetchone()

        return row is not None

    @staticmethod
    def _get_stock_record_tx(
        conn,
        warehouse_id,
        entity_type,
        entity_id
    ):
        normalized = (
            WarehouseRepository
            ._normalize_entity_type(entity_type)
        )

        if normalized == "FINISHED_PRODUCT":
            linked_product = conn.execute(
                """
                SELECT producto_comercial_id
                FROM productos_terminados
                WHERE id = ?
                """,
                (entity_id,)
            ).fetchone()

            if (
                linked_product
                and linked_product["producto_comercial_id"]
            ):
                normalized = "PRODUCT"
                entity_id = linked_product[
                    "producto_comercial_id"
                ]

        field = WarehouseRepository._entity_field(
            normalized
        )

        return conn.execute(
            f"""
            SELECT
                id,
                deposito_id,
                producto_id,
                materia_prima_id,
                producto_terminado_id,
                cantidad,
                modificado_en
            FROM stock_deposito
            WHERE deposito_id = ?
            AND {field} = ?
            """,
            (
                warehouse_id,
                entity_id,
            )
        ).fetchone()

    @staticmethod
    def _create_stock_record_tx(
        conn,
        warehouse_id,
        entity_type,
        entity_id
    ):
        normalized = (
            WarehouseRepository
            ._normalize_entity_type(entity_type)
        )

        WarehouseRepository._ensure_active_warehouse_tx(
            conn,
            warehouse_id
        )

        if not WarehouseRepository._entity_exists_tx(
            conn,
            normalized,
            entity_id
        ):
            raise ValueError(
                "La entidad de inventario no existe."
            )

        values = {
            "producto_id": None,
            "materia_prima_id": None,
            "producto_terminado_id": None,
        }

        entity_field = (
            WarehouseRepository
            .ENTITY_FIELDS[normalized]
        )

        values[entity_field] = entity_id

        conn.execute(
            """
            INSERT OR IGNORE INTO stock_deposito(
                deposito_id,
                producto_id,
                materia_prima_id,
                producto_terminado_id,
                cantidad
            )
            VALUES(?,?,?,?,0)
            """,
            (
                warehouse_id,
                values["producto_id"],
                values["materia_prima_id"],
                values["producto_terminado_id"],
            )
        )

        record = (
            WarehouseRepository._get_stock_record_tx(
                conn,
                warehouse_id,
                normalized,
                entity_id
            )
        )

        if not record:
            raise RuntimeError(
                "No se pudo crear el registro de stock."
            )

        return record

    @staticmethod
    def _get_or_create_stock_record_tx(
        conn,
        warehouse_id,
        entity_type,
        entity_id
    ):
        normalized = (
            WarehouseRepository
            ._normalize_entity_type(entity_type)
        )
        if normalized == "FINISHED_PRODUCT":
            linked_product = conn.execute(
                """
                SELECT producto_comercial_id
                FROM productos_terminados
                WHERE id = ?
                """,
                (entity_id,)
            ).fetchone()
            if (
                linked_product
                and linked_product["producto_comercial_id"]
            ):
                normalized = "PRODUCT"
                entity_id = linked_product[
                    "producto_comercial_id"
                ]

        record = (
            WarehouseRepository._get_stock_record_tx(
                conn,
                warehouse_id,
                normalized,
                entity_id
            )
        )

        if record:
            return record

        return WarehouseRepository._create_stock_record_tx(
            conn,
            warehouse_id,
            normalized,
            entity_id
        )

    @staticmethod
    def register_movement_tx(
        conn,
        warehouse_id,
        stock_record_id,
        movement_type,
        quantity,
        stock_before,
        stock_after,
        source_warehouse_id=None,
        destination_warehouse_id=None,
        reference="",
        observation="",
        user=""
    ):
        movement_type = str(
            movement_type or ""
        ).strip().upper()

        if not movement_type:
            raise ValueError(
                "El tipo de movimiento es obligatorio."
            )

        quantity = float(quantity)
        stock_before = float(stock_before)
        stock_after = float(stock_after)

        if stock_before < 0 or stock_after < 0:
            raise ValueError(
                "Un movimiento no puede producir stock negativo."
            )

        movement_user = (
            user.get("usuario", "")
            if isinstance(user, dict)
            else str(user or "")
        )

        cur = conn.execute(
            """
            INSERT INTO movimientos_deposito(
                deposito_id,
                stock_deposito_id,
                tipo,
                cantidad,
                stock_anterior,
                stock_nuevo,
                deposito_origen_id,
                deposito_destino_id,
                referencia,
                observacion,
                usuario
            )
            VALUES(?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                warehouse_id,
                stock_record_id,
                movement_type,
                quantity,
                stock_before,
                stock_after,
                source_warehouse_id,
                destination_warehouse_id,
                reference,
                observation,
                movement_user,
            )
        )

        return cur.lastrowid

    @staticmethod
    def increase_stock_tx(
        conn,
        warehouse_id,
        entity_type,
        entity_id,
        quantity,
        movement_type="ENTRADA",
        reference="",
        observation="",
        user="",
        source_warehouse_id=None,
        destination_warehouse_id=None
    ):
        quantity = (
            WarehouseRepository
            ._validate_positive_quantity(quantity)
        )

        WarehouseRepository._ensure_active_warehouse_tx(
            conn,
            warehouse_id
        )

        record = (
            WarehouseRepository
            ._get_or_create_stock_record_tx(
                conn,
                warehouse_id,
                entity_type,
                entity_id
            )
        )

        stock_before = float(
            record["cantidad"]
        )

        stock_after = (
            stock_before + quantity
        )

        conn.execute(
            """
            UPDATE stock_deposito
            SET
                cantidad = ?,
                modificado_en = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                stock_after,
                record["id"],
            )
        )

        WarehouseRepository._sync_legacy_stock_tx(
            conn,
            entity_type,
            entity_id
        )

        WarehouseRepository.register_movement_tx(
            conn=conn,
            warehouse_id=warehouse_id,
            stock_record_id=record["id"],
            movement_type=movement_type,
            quantity=quantity,
            stock_before=stock_before,
            stock_after=stock_after,
            source_warehouse_id=source_warehouse_id,
            destination_warehouse_id=destination_warehouse_id,
            reference=reference,
            observation=observation,
            user=user
        )

        return stock_after

    @staticmethod
    def decrease_stock_tx(
        conn,
        warehouse_id,
        entity_type,
        entity_id,
        quantity,
        movement_type="SALIDA",
        reference="",
        observation="",
        user="",
        source_warehouse_id=None,
        destination_warehouse_id=None
    ):
        quantity = (
            WarehouseRepository
            ._validate_positive_quantity(quantity)
        )

        WarehouseRepository._ensure_active_warehouse_tx(
            conn,
            warehouse_id
        )

        record = (
            WarehouseRepository._get_stock_record_tx(
                conn,
                warehouse_id,
                entity_type,
                entity_id
            )
        )

        if not record:
            raise ValueError(
                "No existe stock de la entidad en el depósito."
            )

        stock_before = float(
            record["cantidad"]
        )

        if quantity > stock_before:
            raise ValueError(
                "Stock insuficiente en el depósito."
            )

        stock_after = (
            stock_before - quantity
        )

        conn.execute(
            """
            UPDATE stock_deposito
            SET
                cantidad = ?,
                modificado_en = CURRENT_TIMESTAMP
            WHERE id = ?
            AND cantidad >= ?
            """,
            (
                stock_after,
                record["id"],
                quantity,
            )
        )

        WarehouseRepository._sync_legacy_stock_tx(
            conn,
            entity_type,
            entity_id
        )

        WarehouseRepository.register_movement_tx(
            conn=conn,
            warehouse_id=warehouse_id,
            stock_record_id=record["id"],
            movement_type=movement_type,
            quantity=quantity,
            stock_before=stock_before,
            stock_after=stock_after,
            source_warehouse_id=source_warehouse_id,
            destination_warehouse_id=destination_warehouse_id,
            reference=reference,
            observation=observation,
            user=user
        )

        return stock_after

    @staticmethod
    def adjust_stock_tx(
        conn,
        warehouse_id,
        entity_type,
        entity_id,
        new_stock,
        movement_type="AJUSTE",
        reference="",
        observation="",
        user=""
    ):
        new_stock = (
            WarehouseRepository
            ._validate_non_negative_quantity(new_stock)
        )

        WarehouseRepository._ensure_active_warehouse_tx(
            conn,
            warehouse_id
        )

        record = (
            WarehouseRepository
            ._get_or_create_stock_record_tx(
                conn,
                warehouse_id,
                entity_type,
                entity_id
            )
        )

        stock_before = float(
            record["cantidad"]
        )

        difference = (
            new_stock - stock_before
        )

        conn.execute(
            """
            UPDATE stock_deposito
            SET
                cantidad = ?,
                modificado_en = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                new_stock,
                record["id"],
            )
        )

        WarehouseRepository._sync_legacy_stock_tx(
            conn,
            entity_type,
            entity_id
        )

        WarehouseRepository.register_movement_tx(
            conn=conn,
            warehouse_id=warehouse_id,
            stock_record_id=record["id"],
            movement_type=movement_type,
            quantity=difference,
            stock_before=stock_before,
            stock_after=new_stock,
            reference=reference,
            observation=observation,
            user=user
        )

        return new_stock

    @staticmethod
    def _sync_legacy_stock_tx(
        conn,
        entity_type,
        entity_id
    ):
        normalized = (
            WarehouseRepository
            ._normalize_entity_type(entity_type)
        )

        if normalized == "PRODUCT":
            table = "productos"
            field = "producto_id"
        elif normalized == "RAW_MATERIAL":
            table = "materias_primas"
            field = "materia_prima_id"
        else:
            table = "productos_terminados"
            field = "producto_terminado_id"

        total = conn.execute(
            f"""
            SELECT COALESCE(SUM(cantidad), 0) AS total
            FROM stock_deposito
            WHERE {field} = ?
            """,
            (entity_id,)
        ).fetchone()["total"]

        if normalized == "FINISHED_PRODUCT":
            mapping = conn.execute(
                """
                SELECT producto_comercial_id
                FROM productos_terminados
                WHERE id = ?
                """,
                (entity_id,)
            ).fetchone()

            if mapping and mapping["producto_comercial_id"]:
                commercial_total = conn.execute(
                    """
                    SELECT COALESCE(SUM(cantidad), 0) AS total
                    FROM stock_deposito
                    WHERE producto_id = ?
                    """,
                    (mapping["producto_comercial_id"],)
                ).fetchone()["total"]
                total = commercial_total

        conn.execute(
            f"""
            UPDATE {table}
            SET stock = ?
            WHERE id = ?
            """,
            (float(total or 0), entity_id)
        )

    @staticmethod
    def link_finished_product(
        finished_product_id,
        commercial_product_id,
        user=""
    ):
        finished_product_id = int(finished_product_id)
        commercial_product_id = int(commercial_product_id)

        with get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")

            finished = conn.execute(
                """
                SELECT
                    id,
                    nombre,
                    producto_comercial_id
                FROM productos_terminados
                WHERE id = ?
                """,
                (finished_product_id,)
            ).fetchone()
            commercial = conn.execute(
                """
                SELECT id, nombre
                FROM productos
                WHERE id = ?
                """,
                (commercial_product_id,)
            ).fetchone()

            if not finished or not commercial:
                raise ValueError(
                    "El Producto Terminado o el Producto Comercial "
                    "no existe."
                )

            if finished["producto_comercial_id"] == commercial_product_id:
                return {
                    "finished_product_id": finished_product_id,
                    "commercial_product_id": commercial_product_id,
                    "changed": False,
                }

            if finished["producto_comercial_id"] is not None:
                raise ValueError(
                    "El Producto Terminado ya está asociado a otro "
                    "Producto Comercial."
                )

            existing_link = conn.execute(
                """
                SELECT id
                FROM productos_terminados
                WHERE producto_comercial_id = ?
                """,
                (commercial_product_id,)
            ).fetchone()
            if existing_link:
                raise ValueError(
                    "El Producto Comercial ya está asociado a otro "
                    "Producto Terminado."
                )

            finished_rows = conn.execute(
                """
                SELECT deposito_id, cantidad
                FROM stock_deposito
                WHERE producto_terminado_id = ?
                """,
                (finished_product_id,)
            ).fetchall()
            commercial_rows = conn.execute(
                """
                SELECT deposito_id, cantidad
                FROM stock_deposito
                WHERE producto_id = ?
                """,
                (commercial_product_id,)
            ).fetchall()

            finished_by_warehouse = {
                row["deposito_id"]: float(row["cantidad"])
                for row in finished_rows
            }
            commercial_by_warehouse = {
                row["deposito_id"]: float(row["cantidad"])
                for row in commercial_rows
            }
            differences = []
            for warehouse_id in sorted(
                set(finished_by_warehouse)
                | set(commercial_by_warehouse)
            ):
                finished_stock = finished_by_warehouse.get(
                    warehouse_id,
                    0.0
                )
                commercial_stock = commercial_by_warehouse.get(
                    warehouse_id,
                    0.0
                )
                if abs(finished_stock - commercial_stock) >= 0.000001:
                    warehouse = conn.execute(
                        """
                        SELECT nombre
                        FROM depositos
                        WHERE id = ?
                        """,
                        (warehouse_id,)
                    ).fetchone()
                    warehouse_name = (
                        warehouse["nombre"]
                        if warehouse
                        else f"Depósito {warehouse_id}"
                    )
                    differences.append(
                        f"{warehouse_name}: PT={finished_stock:g}, "
                        f"Producto={commercial_stock:g}"
                    )

            if differences:
                raise ValueError(
                    "No se puede asociar: las existencias deben "
                    "coincidir en cada depósito. Conciliá primero: "
                    + "; ".join(differences)
                )

            for row in finished_rows:
                stock_before = float(row["cantidad"])
                if stock_before <= 0:
                    continue
                record = conn.execute(
                    """
                    SELECT id
                    FROM stock_deposito
                    WHERE deposito_id = ?
                    AND producto_terminado_id = ?
                    """,
                    (row["deposito_id"], finished_product_id)
                ).fetchone()
                conn.execute(
                    """
                    UPDATE stock_deposito
                    SET cantidad = 0,
                        modificado_en = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (record["id"],)
                )
                WarehouseRepository.register_movement_tx(
                    conn=conn,
                    warehouse_id=row["deposito_id"],
                    stock_record_id=record["id"],
                    movement_type="ASOCIACION_PT_PRODUCTO",
                    quantity=-stock_before,
                    stock_before=stock_before,
                    stock_after=0,
                    reference=(
                        f"PT-{finished_product_id}/"
                        f"PRODUCTO-{commercial_product_id}"
                    ),
                    observation=(
                        "Se conserva el saldo equivalente en el "
                        "Producto Comercial asociado."
                    ),
                    user=user
                )

            conn.execute(
                """
                UPDATE productos_terminados
                SET producto_comercial_id = ?
                WHERE id = ?
                """,
                (
                    commercial_product_id,
                    finished_product_id
                )
            )

            if isinstance(
                user,
                dict
            ):

                audit_user = user

            else:

                audit_user_row = conn.execute(
                    """
                    SELECT id, usuario
                    FROM usuarios
                    WHERE usuario = ?
                    """,
                    (user,)
                ).fetchone()

                audit_user = (
                    dict(audit_user_row)
                    if audit_user_row
                    else None
                )

            AuditRepository.log(
                audit_user,
                "ASOCIAR_PRODUCTO_TERMINADO",
                "Productos Terminados",
                (
                    f"{finished['nombre']} ↔ "
                    f"{commercial['nombre']}"
                ),
                conn=conn
            )

            return {
                "finished_product_id": finished_product_id,
                "commercial_product_id": commercial_product_id,
                "changed": True,
            }

    @staticmethod
    def increase_stock(
        warehouse_id,
        entity_type,
        entity_id,
        quantity,
        movement_type="ENTRADA",
        reference="",
        observation="",
        user=""
    ):
        with get_connection() as conn:
            return WarehouseRepository.increase_stock_tx(
                conn=conn,
                warehouse_id=warehouse_id,
                entity_type=entity_type,
                entity_id=entity_id,
                quantity=quantity,
                movement_type=movement_type,
                reference=reference,
                observation=observation,
                user=user
            )

    @staticmethod
    def decrease_stock(
        warehouse_id,
        entity_type,
        entity_id,
        quantity,
        movement_type="SALIDA",
        reference="",
        observation="",
        user=""
    ):
        with get_connection() as conn:
            return WarehouseRepository.decrease_stock_tx(
                conn=conn,
                warehouse_id=warehouse_id,
                entity_type=entity_type,
                entity_id=entity_id,
                quantity=quantity,
                movement_type=movement_type,
                reference=reference,
                observation=observation,
                user=user
            )

    @staticmethod
    def adjust_stock(
        warehouse_id,
        entity_type,
        entity_id,
        new_stock,
        movement_type="AJUSTE",
        reference="",
        observation="",
        user=""
    ):
        with get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            result = WarehouseRepository.adjust_stock_tx(
                conn=conn,
                warehouse_id=warehouse_id,
                entity_type=entity_type,
                entity_id=entity_id,
                new_stock=new_stock,
                movement_type=movement_type,
                reference=reference,
                observation=observation,
                user=user
            )
            username = (
                user.get("usuario")
                if isinstance(user, dict)
                else str(user or "")
            )
            audit_user = user if isinstance(user, dict) else None
            if not audit_user and username:
                row = conn.execute(
                    """
                    SELECT id, usuario
                    FROM usuarios
                    WHERE usuario = ?
                    """,
                    (username,)
                ).fetchone()
                audit_user = dict(row) if row else None

            AuditRepository.log(
                audit_user,
                "AJUSTE_STOCK_DEPOSITO",
                "Depósitos",
                (
                    f"{entity_type} {entity_id} | "
                    f"{warehouse_id} | "
                    f"Nuevo saldo: {float(new_stock):g} | "
                    f"{reference or observation}"
                ),
                conn=conn
            )
            return result

    @staticmethod
    def get_legacy_comparison():
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    'PRODUCT' AS entity_type,
                    p.id AS entity_id,
                    p.nombre AS entity_name,
                    CAST(p.stock AS REAL) AS legacy_stock,
                    COALESCE(
                        (
                            SELECT SUM(sd.cantidad)
                            FROM stock_deposito sd
                            WHERE sd.producto_id = p.id
                        ),
                        0
                    ) AS warehouse_stock
                FROM productos p

                UNION ALL

                SELECT
                    'RAW_MATERIAL' AS entity_type,
                    mp.id AS entity_id,
                    mp.nombre AS entity_name,
                    CAST(mp.stock AS REAL) AS legacy_stock,
                    COALESCE(
                        (
                            SELECT SUM(sd.cantidad)
                            FROM stock_deposito sd
                            WHERE sd.materia_prima_id = mp.id
                        ),
                        0
                    ) AS warehouse_stock
                FROM materias_primas mp

                UNION ALL

                SELECT
                    'FINISHED_PRODUCT' AS entity_type,
                    pt.id AS entity_id,
                    pt.nombre AS entity_name,
                    CAST(pt.stock AS REAL) AS legacy_stock,
                    COALESCE(
                        (
                            SELECT SUM(sd.cantidad)
                            FROM stock_deposito sd
                            WHERE
                                CASE
                                    WHEN pt.producto_comercial_id
                                        IS NOT NULL
                                    THEN sd.producto_id
                                        = pt.producto_comercial_id
                                    ELSE sd.producto_terminado_id = pt.id
                                END
                        ),
                        0
                    ) AS warehouse_stock
                FROM productos_terminados pt

                ORDER BY
                    entity_type,
                    entity_name
                """
            ).fetchall()

            result = []

            for row in rows:
                item = dict(row)

                legacy = float(
                    item["legacy_stock"] or 0
                )

                warehouse = float(
                    item["warehouse_stock"] or 0
                )

                item["legacy_stock"] = legacy
                item["warehouse_stock"] = warehouse
                item["difference"] = (
                    warehouse - legacy
                )
                item["matches"] = (
                    abs(item["difference"]) < 0.000001
                )

                result.append(item)

            return result
