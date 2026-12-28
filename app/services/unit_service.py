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

    @staticmethod
    def update(old_name, new_name):
        if not old_name or not new_name:
            return
        UnitRepository.update(old_name, new_name)

    @staticmethod
    def delete(nombre):
        if not nombre:
            return
        UnitRepository.delete(nombre)

    @staticmethod
    def is_used(nombre):
        return UnitRepository.is_in_use(nombre)

    @staticmethod
    def move(nombre, step):
        if not nombre:
            return
        UnitRepository.move(nombre, step)