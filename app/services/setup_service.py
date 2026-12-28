from app.infrastructure.security import (
    hash_password
)

from app.repositories.user_repository import (
    UserRepository
)

from app.infrastructure.security import (
    hash_password
)

from app.repositories.user_repository import (
    UserRepository
)

from app.services.config_service import (
    ConfigService
)


class SetupService:

    @staticmethod
    def create_first_admin(
        company_name,
        company_cuit,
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

        ConfigService.set(
            "nombre_comercio",
            company_name
        )

        if company_cuit:

            ConfigService.set(
                "cuit",
                company_cuit
            )

        return uid