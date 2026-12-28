from app.repositories.production_repository import (
    ProductionRepository
)

class ProductionService:

    @staticmethod
    def can_manage_production(user):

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
                "puede_producir",
                0
            )

        )

    @staticmethod
    def get_products():
        return ProductionRepository.get_products()

    @staticmethod
    def get_active_warehouses():
        return ProductionRepository.get_active_warehouses()
    
    @staticmethod
    def get_orders():
        return ProductionRepository.get_orders()
    
    @staticmethod
    def get_order(order_id):
        return ProductionRepository.get_order(
            order_id
        )


    @staticmethod
    def create_order(
        user,
        product_id,
        quantity,
        username,
        observations=""
    ):

        if not ProductionService.can_manage_production(
            user
        ):
            raise PermissionError(
                "No posee permisos para producir."
            )

        return ProductionRepository.create_order(
            product_id,
            quantity,
            username,
            observations
        )

    @staticmethod
    def execute_order(
        user,
        product_id,
        quantity,
        raw_material_warehouse_id,
        finished_product_warehouse_id
    ):

        if not ProductionService.can_manage_production(
            user
        ):
            raise PermissionError(
                "No posee permisos para producir."
            )

        username = user.get(
            "usuario"
        )

        return ProductionRepository.execute_production(
            product_id=product_id,
            quantity=quantity,
            user=username,
            raw_material_warehouse_id=(
                raw_material_warehouse_id
            ),
            finished_product_warehouse_id=(
                finished_product_warehouse_id
            ),
            audit_user=user
        )