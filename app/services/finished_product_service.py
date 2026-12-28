from app.repositories.finished_product_repository import (
    FinishedProductRepository
)


class FinishedProductService:

    @staticmethod
    def get_all():
        return FinishedProductRepository.get_all()

    @staticmethod
    def get_active():
        return FinishedProductRepository.get_active()

    @staticmethod
    def get_by_id(product_id):
        return FinishedProductRepository.get_by_id(
            product_id
        )

    @staticmethod
    def create(data):
        return FinishedProductRepository.create(
            data
        )

    @staticmethod
    def update(
        product_id,
        data
    ):
        FinishedProductRepository.update(
            product_id,
            data
        )

    @staticmethod
    def update_stock(
        product_id,
        stock
    ):
        FinishedProductRepository.update_stock(
            product_id,
            stock
        )

    @staticmethod
    def set_active(
        product_id,
        active
    ):
        FinishedProductRepository.set_active(
            product_id,
            active
        )
        
    @staticmethod
    def get_movements(product_id):

        return (
            FinishedProductRepository
            .get_movements(product_id)
        )

    @staticmethod
    def link_commercial_product(
        finished_product_id,
        commercial_product_id,
        user
    ):
        from app.services.warehouse_service import (
            WarehouseService
        )

        return WarehouseService.link_finished_product(
            user,
            finished_product_id,
            commercial_product_id
        )

    @staticmethod
    def adjust_stock(
        product_id,
        new_stock,
        user="",
        reference="",
        observation=""
    ):

        product = (
            FinishedProductRepository
            .get_by_id(product_id)
        )

        if not product:

            raise ValueError(
                "El producto no existe."
            )

        stock_before = float(
            product["stock"]
        )

        FinishedProductRepository.update_stock(
            product_id,
            new_stock
        )

        FinishedProductRepository.register_movement(
            product_id=product_id,
            movement_type="AJUSTE",
            quantity=(
                new_stock -
                stock_before
            ),
            stock_before=stock_before,
            stock_after=new_stock,
            reference=reference,
            observation=observation,
            user=user
        )