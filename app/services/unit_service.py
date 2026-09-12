from app.repositories.unit_repository import UnitRepository


class UnitService:

    @staticmethod
    def get_all_active():
        return UnitRepository.get_all_active()

    @staticmethod
    def create(nombre):
        if not nombre:
            return

        UnitRepository.create(nombre)