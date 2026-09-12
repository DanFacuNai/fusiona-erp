from app.repositories.client_repository import ClientRepository


class ClientService:

    @staticmethod
    def search(text=""):
        return ClientRepository.search(text)

    @staticmethod
    def get_by_id(client_id):
        return ClientRepository.get_by_id(client_id)

    @staticmethod
    def create(data):
        return ClientRepository.create(data)

    @staticmethod
    def update(client_id, data):
        ClientRepository.update(
            client_id,
            data
        )

    @staticmethod
    def set_active(client_id, active):
        ClientRepository.set_active(
            client_id,
            active
        )