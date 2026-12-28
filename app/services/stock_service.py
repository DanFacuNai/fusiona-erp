from app.services.audit_service import AuditService
from app.repositories.stock_repository import StockRepository

class StockService:
    @staticmethod
    def can_edit_stock(user):

        if not user:
            return False

        if user.get("rol") == "dueno":
            return True

        return bool(
            user.get(
                "permisos",
                {}
            ).get(
                "puede_editar_stock",
                0
            )
        )

    @staticmethod
    def get_alerts(
        active_only=True,
        producto_id=None,
        tipo=None,
        fecha_from=None,
        fecha_to=None,
        alert_id=None
    ):
        alerts = StockRepository.get_alerts(
            active_only=active_only,
            producto_id=producto_id,
            tipo=tipo,
            fecha_from=fecha_from,
            fecha_to=fecha_to
        )

        user_ids = {
            alert.get("atendido_por")
            for alert in alerts
            if alert.get("atendido_por")
        }

        user_names = StockRepository.get_user_names(
            user_ids
        )

        for alert in alerts:
            alert["atendido_por_nombre"] = (
                user_names.get(
                    alert.get("atendido_por")
                )
            )

        if alert_id is not None:
            alerts = [
                alert
                for alert in alerts
                if alert.get("id") == alert_id
            ]

        return alerts

    @staticmethod
    def get_product_detail(product_id):
        return StockRepository.get_product_detail(
            product_id
        )


    @staticmethod
    def save_stock_config(
        producto_id,
        minimo,
        critico,
        punto_reposicion,
        cantidad_recomendada,
        habilitado,
        prioridad,
        user
    ):

        if not StockService.can_edit_stock(
            user
        ):
            raise PermissionError(
                "No posee permisos para modificar configuraciones de stock."
            )

        StockRepository.save_stock_config(
            producto_id,
            minimo,
            critico,
            punto_reposicion,
            cantidad_recomendada,
            habilitado,
            prioridad
        )

        AuditService.log(
            user,
            "MODIFICAR_CONFIG_STOCK",
            "Stock",
            f"Producto {producto_id}"
        )

    @staticmethod
    def create_manual_alert(
        product_id,
        user,
        detail
    ):

        if not StockService.can_edit_stock(
            user
        ):
            raise PermissionError(
                "No posee permisos para generar alertas manuales."
            )

        return StockRepository.create_manual_alert(
            product_id,
            user,
            detail
        )

    @staticmethod
    def acknowledge_alert(
        alert_id,
        user
    ):

        if not StockService.can_edit_stock(
            user
        ):
            raise PermissionError(
                "No posee permisos para gestionar alertas."
            )

        return StockRepository.acknowledge_stock_alert(
            alert_id,
            user
        )

def get_stock_snapshot():
    return StockRepository.get_stock_snapshot()


def get_stock_summary(limit=500):
    return StockRepository.get_stock_summary(limit)


def evaluate_stock_levels(user=None):

    rows = StockRepository.get_products_for_alert_evaluation()

    for r in rows:

        producto_id = r["id"]
        stock = r["stock"]

        cfg = (
            StockRepository.get_stock_config(
                producto_id
            )
            or {}
        )

        enabled = cfg.get("alert_enabled", 1)

        minimo = cfg.get(
            "stock_minimo",
            r["stock_minimo"] or 0
        )

        critico = cfg.get(
            "stock_critico",
            0
        )

        if not enabled:
            continue

        if stock <= 0:

            StockRepository.create_stock_alert(
                producto_id,
                "SIN_STOCK",
                0,
                stock,
                user["id"] if user else None,
                None
            )

            AuditService.log(
                user,
                "ALERTA_STOCK_SIN",
                "Stock",
                f"Producto {producto_id} sin stock"
            )

        elif critico and stock <= critico:

            StockRepository.create_stock_alert(
                producto_id,
                "CRITICO",
                critico,
                stock,
                user["id"] if user else None,
                None
            )

            AuditService.log(
                user,
                "ALERTA_STOCK_CRITICO",
                "Stock",
                f"Producto {producto_id} stock critico {stock}"
            )

        elif minimo and stock <= minimo:

            StockRepository.create_stock_alert(
                producto_id,
                "BAJO",
                minimo,
                stock,
                user["id"] if user else None,
                None
            )

            AuditService.log(
                user,
                "ALERTA_STOCK_BAJO",
                "Stock",
                f"Producto {producto_id} stock bajo {stock}"
            )


def ensure_stock_config_exists(producto_id):
    return StockRepository.create_default_stock_config(
        producto_id
    )



def resolve_stock_alerts(user=None):

    alerts = StockRepository.get_alerts(
        active_only=True
    )

    for alert in alerts:

        producto_id = alert.get(
            "producto_id"
        )

        stock = StockRepository.get_product_stock(
            producto_id
        )

        if stock is None:
            continue

        cfg = (
            StockRepository.get_stock_config(
                producto_id
            )
            or {}
        )

        minimo = cfg.get(
            "stock_minimo",
            0
        )

        critico = cfg.get(
            "stock_critico",
            0
        )

        tipo = alert.get("tipo")

        cleared = False

        if tipo == "SIN_STOCK" and stock > 0:
            cleared = True

        elif tipo == "CRITICO" and stock > critico:
            cleared = True

        elif tipo == "BAJO" and stock > minimo:
            cleared = True

        elif tipo == "MANUAL":
            cleared = False

        if cleared:

            try:

                StockRepository.acknowledge_stock_alert(
                    alert["id"],
                    user
                )

            except Exception:

                try:

                    StockRepository.mark_alert_attended(
                        alert["id"]
                    )

                except Exception:
                    pass
                

