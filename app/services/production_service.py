from app.repositories.production_repository import (
    ProductionRepository
)
from app.services.bom_service import (
    BomService
)

from app.services.raw_material_service import (
    RawMaterialService
)

from app.services.finished_product_service import (
    FinishedProductService
)


class ProductionService:

    @staticmethod
    def get_products():

        return (
            ProductionRepository.get_products()
        )

    @staticmethod
    def create_order(
        product_id,
        quantity,
        user,
        observations=""
    ):

        return (
            ProductionRepository.create_order(
                product_id,
                quantity,
                user,
                observations
            )
        )
    
    @staticmethod
    def execute_order(
        product_id,
        quantity,
        user
    ):

        components = (
            BomService.get_components(
                product_id
            )
        )

        if not components:

            raise ValueError(
                "El producto no posee BOM."
            )

        #
        # VALIDACIÓN DE STOCK
        #

        for component in components:

            required = (
                component["cantidad"]
                * quantity
            )

            available = float(
                component[
                    "stock_materia_prima"
                ]
            )

            if available < required:

                raise ValueError(
                    (
                        f"Stock insuficiente: "
                        f"{component['materia_prima']}"
                    )
                )

        #
        # CONSUMO MP
        #

        for component in components:

            required = (
                component["cantidad"]
                * quantity
            )

            material_id = (
                component[
                    "materia_prima_id"
                ]
            )

            RawMaterialService.decrease_stock(
                material_id,
                required,
                user=user,
                observation="Producción"
            )

        #
        # STOCK PT
        #

        product = (
            FinishedProductService
            .get_by_id(product_id)
        )

        current_stock = float(
            product["stock"]
        )

        FinishedProductService.adjust_stock(
            product_id,
            current_stock + quantity,
            user=user,
            observation="Producción"
        )

    