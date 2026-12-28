import math

from app.database import get_connection
from app.repositories.warehouse_repository import (
    WarehouseRepository
)
from app.repositories.audit_repository import (
    AuditRepository
)


class WarehouseService:
    ENTITY_PRODUCT = "PRODUCT"
    ENTITY_RAW_MATERIAL = "RAW_MATERIAL"
    ENTITY_FINISHED_PRODUCT = "FINISHED_PRODUCT"

    @staticmethod
    def get_all():
        return WarehouseRepository.get_all()

    @staticmethod
    def get_active():
        return WarehouseRepository.get_active()

    @staticmethod
    def get_by_id(warehouse_id):
        warehouse = WarehouseRepository.get_by_id(
            warehouse_id
        )

        if not warehouse:
            raise ValueError(
                "El depósito no existe."
            )

        return warehouse

    @staticmethod
    def get_main():
        warehouse = WarehouseRepository.get_main()

        if not warehouse:
            raise ValueError(
                "No existe un depósito principal configurado."
            )

        return warehouse

    @staticmethod
    def create(
        user,
        code,
        name,
        description="",
        is_main=False
    ):
        if not WarehouseService.can_manage_warehouses(user):
            raise PermissionError(
                "No posee permisos para administrar depósitos."
            )
        code = str(code or "").strip().upper()
        name = str(name or "").strip()
        description = str(
            description or ""
        ).strip()

        if not code:
            raise ValueError(
                "Debe ingresar un código de depósito."
            )

        if not name:
            raise ValueError(
                "Debe ingresar un nombre de depósito."
            )

        existing = WarehouseRepository.get_by_code(
            code
        )

        if existing:
            raise ValueError(
                f"Ya existe un depósito con código '{code}'."
            )

        same_name = next(
            (
                warehouse
                for warehouse in WarehouseRepository.get_all()
                if (
                    warehouse["nombre"].strip().casefold()
                    == name.casefold()
                )
            ),
            None
        )
        if same_name:
            raise ValueError(
                f"Ya existe un depósito con nombre "
                f"'{same_name['nombre']}'."
            )

        return WarehouseRepository.create(
            code=code,
            name=name,
            description=description,
            is_main=is_main,
            active=True
        )

    @staticmethod
    def set_active(
        user,
        warehouse_id,
        active
    ):
        if not WarehouseService.can_manage_warehouses(user):
            raise PermissionError(
                "No posee permisos para administrar depósitos."
            )

        WarehouseService.get_by_id(
            warehouse_id
        )

        WarehouseRepository.set_active(
            warehouse_id,
            bool(active)
        )

    @staticmethod
    def set_main(
        user,
        warehouse_id
    ):
        if not WarehouseService.can_manage_warehouses(user):
            raise PermissionError(
                "No posee permisos para administrar depósitos."
            )
        warehouse = WarehouseService.get_by_id(
            warehouse_id
        )

        if not warehouse["activo"]:
            raise ValueError(
                "No se puede establecer como principal "
                "un depósito inactivo."
            )

        WarehouseRepository.set_main(
            warehouse_id
        )

    @staticmethod
    def get_stock(
        warehouse_id,
        entity_type,
        entity_id
    ):
        WarehouseService.get_by_id(
            warehouse_id
        )

        return WarehouseRepository.get_stock(
            warehouse_id,
            entity_type,
            entity_id
        )

    @staticmethod
    def get_total_stock(
        entity_type,
        entity_id
    ):
        return (
            WarehouseRepository
            .get_entity_total_stock(
                entity_type,
                entity_id
            )
        )

    @staticmethod
    def get_warehouse_stock(
        warehouse_id
    ):
        WarehouseService.get_by_id(
            warehouse_id
        )

        return (
            WarehouseRepository
            .get_warehouse_stock(
                warehouse_id
            )
        )

    @staticmethod
    def get_movements(
        warehouse_id=None,
        stock_record_id=None,
        limit=200
    ):
        if warehouse_id is not None:
            WarehouseService.get_by_id(
                warehouse_id
            )

        return WarehouseRepository.get_movements(
            warehouse_id=warehouse_id,
            stock_record_id=stock_record_id,
            limit=limit
        )

    @staticmethod
    def get_entity_catalog(entity_type):
        return WarehouseRepository.get_entity_catalog(
            entity_type
        )

    @staticmethod
    def link_finished_product(
        user,
        finished_product_id,
        commercial_product_id
    ):
        if not WarehouseService.can_manage_warehouses(user):
            raise PermissionError(
                "No posee permisos para administrar depósitos."
            )
        return WarehouseRepository.link_finished_product(
            finished_product_id,
            commercial_product_id,
            user=user
        )

    @staticmethod
    def has_stock(
        warehouse_id,
        entity_type,
        entity_id,
        quantity
    ):
        quantity = float(quantity)

        if not math.isfinite(quantity) or quantity <= 0:
            raise ValueError(
                "La cantidad debe ser un número finito mayor que cero."
            )

        available = WarehouseService.get_stock(
            warehouse_id,
            entity_type,
            entity_id
        )

        return available >= quantity

    @staticmethod
    def require_stock(
        warehouse_id,
        entity_type,
        entity_id,
        quantity
    ):
        quantity = float(quantity)

        if not math.isfinite(quantity) or quantity <= 0:
            raise ValueError(
                "La cantidad debe ser un número finito mayor que cero."
            )

        available = WarehouseService.get_stock(
            warehouse_id,
            entity_type,
            entity_id
        )

        if available < quantity:
            raise ValueError(
                "Stock insuficiente en el depósito. "
                f"Disponible: {available}. "
                f"Requerido: {quantity}."
            )

        return available

    @staticmethod
    def increase_stock(
        warehouse_id,
        entity_type,
        entity_id,
        quantity,
        reference="",
        observation="",
        user=""
    ):
        quantity = float(quantity)

        if quantity <= 0:
            raise ValueError(
                "La cantidad debe ser mayor que cero."
            )

        warehouse = WarehouseService.get_by_id(
            warehouse_id
        )

        if not warehouse["activo"]:
            raise ValueError(
                "No se puede ingresar stock "
                "en un depósito inactivo."
            )

        return WarehouseRepository.increase_stock(
            warehouse_id=warehouse_id,
            entity_type=entity_type,
            entity_id=entity_id,
            quantity=quantity,
            movement_type="ENTRADA",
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
        reference="",
        observation="",
        user=""
    ):
        quantity = float(quantity)

        if quantity <= 0:
            raise ValueError(
                "La cantidad debe ser mayor que cero."
            )

        warehouse = WarehouseService.get_by_id(
            warehouse_id
        )

        if not warehouse["activo"]:
            raise ValueError(
                "No se puede retirar stock "
                "de un depósito inactivo."
            )

        WarehouseService.require_stock(
            warehouse_id,
            entity_type,
            entity_id,
            quantity
        )

        return WarehouseRepository.decrease_stock(
            warehouse_id=warehouse_id,
            entity_type=entity_type,
            entity_id=entity_id,
            quantity=quantity,
            movement_type="SALIDA",
            reference=reference,
            observation=observation,
            user=user
        )

    @staticmethod
    def adjust_stock(
        user,
        warehouse_id,
        entity_type,
        entity_id,
        new_stock,
        reference="",
        observation=""
    ):
        if not WarehouseService.can_manage_warehouses(user):
            raise PermissionError(
                "No posee permisos para administrar depósitos."
            )
        new_stock = float(new_stock)

        if new_stock < 0:
            raise ValueError(
                "El stock no puede ser negativo."
            )

        warehouse = WarehouseService.get_by_id(
            warehouse_id
        )

        if not warehouse["activo"]:
            raise ValueError(
                "No se puede ajustar stock "
                "en un depósito inactivo."
            )

        return WarehouseRepository.adjust_stock(
            warehouse_id=warehouse_id,
            entity_type=entity_type,
            entity_id=entity_id,
            new_stock=new_stock,
            movement_type="AJUSTE",
            reference=reference,
            observation=observation,
            user=user
        )

    @staticmethod
    def can_manage_warehouses(user):

        if not user:
            return False

        if user.get("rol") == "dueno":
            return True

        permissions = user.get(
            "permisos",
            {}
        )

        return bool(

            permissions.get(
                "puede_configurar",
                0
            )

            or

            permissions.get(
                "puede_administrar_depositos",
                0
            )

        )

    @staticmethod
    def transfer(
        user,
        source_warehouse_id,
        destination_warehouse_id,
        entity_type,
        entity_id,
        quantity,
        reference="",
        observation=""
    ):
        if not WarehouseService.can_manage_warehouses(user):
            raise PermissionError(
                "No posee permisos para administrar depósitos."
            )
        quantity = float(quantity)

        if quantity <= 0:
            raise ValueError(
                "La cantidad a transferir "
                "debe ser mayor que cero."
            )

        if (
            source_warehouse_id
            == destination_warehouse_id
        ):
            raise ValueError(
                "El depósito de origen y destino "
                "deben ser diferentes."
            )

        source = WarehouseService.get_by_id(
            source_warehouse_id
        )

        destination = WarehouseService.get_by_id(
            destination_warehouse_id
        )

        if not source["activo"]:
            raise ValueError(
                "El depósito de origen está inactivo."
            )

        if not destination["activo"]:
            raise ValueError(
                "El depósito de destino está inactivo."
            )

        with get_connection() as conn:
            conn.execute("BEGIN IMMEDIATE")

            source_record = (
                WarehouseRepository
                ._get_stock_record_tx(
                    conn,
                    source_warehouse_id,
                    entity_type,
                    entity_id
                )
            )

            if not source_record:
                raise ValueError(
                    "La entidad no posee stock "
                    "en el depósito de origen."
                )

            available = float(
                source_record["cantidad"]
            )

            if available < quantity:
                raise ValueError(
                    "Stock insuficiente en el depósito "
                    "de origen. "
                    f"Disponible: {available}. "
                    f"Requerido: {quantity}."
                )

            WarehouseRepository.decrease_stock_tx(
                conn=conn,
                warehouse_id=source_warehouse_id,
                entity_type=entity_type,
                entity_id=entity_id,
                quantity=quantity,
                movement_type="TRANSFERENCIA_SALIDA",
                reference=reference,
                observation=observation,
                user=user,
                source_warehouse_id=source_warehouse_id,
                destination_warehouse_id=(
                    destination_warehouse_id
                )
            )

            WarehouseRepository.increase_stock_tx(
                conn=conn,
                warehouse_id=destination_warehouse_id,
                entity_type=entity_type,
                entity_id=entity_id,
                quantity=quantity,
                movement_type="TRANSFERENCIA_ENTRADA",
                reference=reference,
                observation=observation,
                user=user,
                source_warehouse_id=source_warehouse_id,
                destination_warehouse_id=(
                    destination_warehouse_id
                )
            )

            username = (
                user.get("usuario")
                if isinstance(user, dict)
                else str(user or "")
            )
            audit_user = (
                user
                if isinstance(user, dict)
                else None
            )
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
                "TRANSFERENCIA_DEPOSITO",
                "Depósitos",
                (
                    f"{entity_type} {entity_id} | "
                    f"{quantity:g} | "
                    f"{source['nombre']} → "
                    f"{destination['nombre']} | "
                    f"{reference or observation}"
                ),
                conn=conn
            )

        return {
            "success": True,
            "source_warehouse_id": (
                source_warehouse_id
            ),
            "destination_warehouse_id": (
                destination_warehouse_id
            ),
            "entity_type": entity_type,
            "entity_id": entity_id,
            "quantity": quantity,
        }

    @staticmethod
    def get_legacy_comparison():
        return (
            WarehouseRepository
            .get_legacy_comparison()
        )

    @staticmethod
    def get_legacy_differences():
        rows = (
            WarehouseRepository
            .get_legacy_comparison()
        )

        return [
            row
            for row in rows
            if not row["matches"]
        ]
