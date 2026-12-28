from app.database import get_connection
from app.repositories.warehouse_repository import (
    WarehouseRepository
)


class WarehouseReconciliationService:
    TOLERANCE = 0.000001

    ENTITY_CONFIG = {
        "PRODUCT": {
            "table": "productos",
            "label": "Producto",
        },
        "RAW_MATERIAL": {
            "table": "materias_primas",
            "label": "Materia Prima",
        },
        "FINISHED_PRODUCT": {
            "table": "productos_terminados",
            "label": "Producto Terminado",
        },
    }

    @staticmethod
    def get_report():
        rows = (
            WarehouseRepository
            .get_legacy_comparison()
        )

        report = []

        for row in rows:
            item = dict(row)

            legacy_stock = float(
                item.get("legacy_stock") or 0
            )

            warehouse_stock = float(
                item.get("warehouse_stock") or 0
            )

            difference = (
                warehouse_stock - legacy_stock
            )

            matches = (
                abs(difference)
                < WarehouseReconciliationService.TOLERANCE
            )

            item["legacy_stock"] = legacy_stock
            item["warehouse_stock"] = warehouse_stock
            item["difference"] = difference
            item["matches"] = matches

            if matches:
                status = "OK"
            elif legacy_stock < 0:
                status = "LEGACY_NEGATIVE"
            elif warehouse_stock > legacy_stock:
                status = "WAREHOUSE_GREATER"
            else:
                status = "LEGACY_GREATER"

            item["status"] = status

            report.append(item)

        return report

    @staticmethod
    def get_differences():
        return [
            row
            for row
            in WarehouseReconciliationService.get_report()
            if not row["matches"]
        ]

    @staticmethod
    def get_summary():
        report = (
            WarehouseReconciliationService
            .get_report()
        )

        summary = {
            "total": len(report),
            "matches": 0,
            "differences": 0,
            "legacy_negative": 0,
            "warehouse_greater": 0,
            "legacy_greater": 0,
            "by_entity_type": {
                "PRODUCT": {
                    "total": 0,
                    "matches": 0,
                    "differences": 0,
                },
                "RAW_MATERIAL": {
                    "total": 0,
                    "matches": 0,
                    "differences": 0,
                },
                "FINISHED_PRODUCT": {
                    "total": 0,
                    "matches": 0,
                    "differences": 0,
                },
            },
        }

        for row in report:
            entity_type = row["entity_type"]

            if entity_type not in summary["by_entity_type"]:
                continue

            entity_summary = (
                summary["by_entity_type"][entity_type]
            )

            entity_summary["total"] += 1

            if row["matches"]:
                summary["matches"] += 1
                entity_summary["matches"] += 1
                continue

            summary["differences"] += 1
            entity_summary["differences"] += 1

            if row["status"] == "LEGACY_NEGATIVE":
                summary["legacy_negative"] += 1

            elif row["status"] == "WAREHOUSE_GREATER":
                summary["warehouse_greater"] += 1

            elif row["status"] == "LEGACY_GREATER":
                summary["legacy_greater"] += 1

        summary["is_reconciled"] = (
            summary["differences"] == 0
        )

        return summary

    @staticmethod
    def assert_reconciled():
        differences = (
            WarehouseReconciliationService
            .get_differences()
        )

        if differences:
            raise ValueError(
                "El inventario Warehouse y el inventario "
                "legacy presentan diferencias. "
                f"Registros inconsistentes: {len(differences)}."
            )

        return True

    @staticmethod
    def sync_entity_to_legacy(
        entity_type,
        entity_id
    ):
        entity_type = str(
            entity_type or ""
        ).strip().upper()

        config = (
            WarehouseReconciliationService
            .ENTITY_CONFIG
            .get(entity_type)
        )

        if not config:
            raise ValueError(
                "Tipo de entidad no válido para conciliación."
            )

        entity_id = int(entity_id)

        warehouse_stock = float(
            WarehouseRepository.get_entity_total_stock(
                entity_type,
                entity_id
            )
        )

        if warehouse_stock < 0:
            raise ValueError(
                "Warehouse contiene una existencia negativa."
            )

        table = config["table"]

        with get_connection() as conn:
            entity = conn.execute(
                f"""
                SELECT
                    id,
                    stock
                FROM {table}
                WHERE id = ?
                """,
                (entity_id,)
            ).fetchone()

            if not entity:
                raise ValueError(
                    f"{config['label']} inexistente."
                )

            legacy_before = float(
                entity["stock"] or 0
            )

            conn.execute(
                f"""
                UPDATE {table}
                SET stock = ?
                WHERE id = ?
                """,
                (
                    warehouse_stock,
                    entity_id,
                )
            )

        return {
            "entity_type": entity_type,
            "entity_id": entity_id,
            "legacy_before": legacy_before,
            "legacy_after": warehouse_stock,
            "warehouse_stock": warehouse_stock,
            "changed": (
                abs(
                    warehouse_stock
                    - legacy_before
                )
                >= WarehouseReconciliationService.TOLERANCE
            ),
        }

    @staticmethod
    def sync_all_to_legacy():
        differences = (
            WarehouseReconciliationService
            .get_differences()
        )

        results = []

        for row in differences:
            result = (
                WarehouseReconciliationService
                .sync_entity_to_legacy(
                    row["entity_type"],
                    row["entity_id"]
                )
            )

            results.append(result)

        remaining = (
            WarehouseReconciliationService
            .get_differences()
        )

        if remaining:
            raise RuntimeError(
                "La conciliación finalizó con "
                f"{len(remaining)} diferencia(s) pendientes."
            )

        return {
            "success": True,
            "updated": len(results),
            "results": results,
        }