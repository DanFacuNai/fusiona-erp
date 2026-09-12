from app.infrastructure.security import (
    hash_password
)

from app.repositories.user_repository import (
    UserRepository
)


class SetupService:

    @staticmethod
    def create_first_admin(
        username,
        nombre,
        password
    ):

        salt, ph = hash_password(password)

        uid = UserRepository.create(
            usuario=username,
            nombre=nombre,
            rol="dueno",
            password_salt=salt,
            password_hash=ph
        )

        UserRepository.save_permissions(
            usuario_id=uid,
            puede_configurar=1,
            puede_editar_productos=1,
            puede_editar_stock=1,
            puede_ver_movimientos=1,
            puede_abrir_cerrar_caja=1,
            puede_registrar_egresos=1
        )

        return uid