from app.repositories.supplier_repository import SupplierRepository


class SupplierService:

    @staticmethod
    def get_all():
        return SupplierRepository.get_all()

    @staticmethod
    def get_by_id(supplier_id):
        return SupplierRepository.get_by_id(supplier_id)

    @staticmethod
    def search(search_text=""):
        return SupplierRepository.search(search_text)

    @staticmethod
    def create(data):
        return SupplierRepository.create(data)

    @staticmethod
    def update(
        supplier_id,
        data
    ):
        SupplierRepository.update(
            supplier_id,
            data
        )

    @staticmethod
    def set_active(
        supplier_id,
        active
    ):
        SupplierRepository.set_active(
            supplier_id,
            active
        )