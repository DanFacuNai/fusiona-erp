from app.repositories.client_repository import (
    ClientRepository
)

class ClientService:

    @staticmethod
    def can_manage_clients(user):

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
                "puede_administrar_clientes",
                0
            )

        )

    @staticmethod
    def search(text=""):
        return ClientRepository.search(text)

    @staticmethod
    def get_by_id(client_id):
        return ClientRepository.get_by_id(
            client_id
        )

    @staticmethod
    def create(
        user,
        data
    ):

        if not ClientService.can_manage_clients(
            user
        ):
            raise PermissionError(
                "No posee permisos para administrar clientes."
            )

        return ClientRepository.create(data)

    @staticmethod
    def update(
        user,
        client_id,
        data
    ):

        if not ClientService.can_manage_clients(
            user
        ):
            raise PermissionError(
                "No posee permisos para administrar clientes."
            )

        ClientRepository.update(
            client_id,
            data
        )

    @staticmethod
    def set_active(
        user,
        client_id,
        active
    ):

        if not ClientService.can_manage_clients(
            user
        ):
            raise PermissionError(
                "No posee permisos para administrar clientes."
            )

        ClientRepository.set_active(
            client_id,
            active
        )