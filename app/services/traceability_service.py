from app.repositories.traceability_repository import (
    TraceabilityRepository
)


class TraceabilityService:

    @staticmethod
    def register_production(
        lot_id,
        product_id,
        components,
        production_quantity,
        user=""
    ):

        for component in components:

            quantity_used = (
                float(
                    component["cantidad"]
                )
                * production_quantity
            )

            TraceabilityRepository.register_material(
                lot_id=lot_id,
                product_id=product_id,
                material_id=component[
                    "materia_prima_id"
                ],
                quantity=quantity_used,
                user=user
            )

    @staticmethod
    def get_lot_traceability(
        lot_id
    ):
        return (
            TraceabilityRepository
            .get_lot_traceability(
                lot_id
            )
        )