from app.repositories.supplier_repository import (
    SupplierRepository
)

class SupplierService:

    @staticmethod
    def can_manage_suppliers(user):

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
                "puede_administrar_proveedores",
                0
            )

        )

    @staticmethod
    def get_all():
        return SupplierRepository.get_all()

    @staticmethod
    def get_by_id(supplier_id):
        return SupplierRepository.get_by_id(
            supplier_id
        )

    @staticmethod
    def search(search_text=""):
        return SupplierRepository.search(
            search_text
        )

    @staticmethod
    def create(
        user,
        data
    ):

        if not SupplierService.can_manage_suppliers(
            user
        ):
            raise PermissionError(
                "No posee permisos para administrar proveedores."
            )

        return SupplierRepository.create(data)

    @staticmethod
    def update(
        user,
        supplier_id,
        data
    ):

        if not SupplierService.can_manage_suppliers(
            user
        ):
            raise PermissionError(
                "No posee permisos para administrar proveedores."
            )

        SupplierRepository.update(
            supplier_id,
            data
        )

    @staticmethod
    def set_active(
        user,
        supplier_id,
        active
    ):

        if not SupplierService.can_manage_suppliers(
            user
        ):
            raise PermissionError(
                "No posee permisos para administrar proveedores."
            )

        SupplierRepository.set_active(
            supplier_id,
            active
        )