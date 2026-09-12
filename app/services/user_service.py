from app.repositories.user_repository import (
    UserRepository
)

class UserService:

    @staticmethod
    def authenticate(
        username,
        password
    ):
        return UserRepository.authenticate(
            username,
            password
        )

    @staticmethod
    def get_by_username(
        username
    ):
        return UserRepository.get_by_username(
            username
        )

    @staticmethod
    def has_users():
        return (
            UserRepository.count_users() > 0
        )

    @staticmethod
    def get_all():
        return UserRepository.get_all()

    @staticmethod
    def create(
        usuario,
        nombre,
        rol,
        password_salt,
        password_hash
    ):
        return UserRepository.create(
            usuario,
            nombre,
            rol,
            password_salt,
            password_hash
        )

    @staticmethod
    def save_permissions(
        usuario_id,
        puede_configurar,
        puede_editar_productos,
        puede_editar_stock,
        puede_ver_movimientos,
        puede_abrir_cerrar_caja,
        puede_registrar_egresos
    ):
        UserRepository.save_permissions(
            usuario_id,
            puede_configurar,
            puede_editar_productos,
            puede_editar_stock,
            puede_ver_movimientos,
            puede_abrir_cerrar_caja,
            puede_registrar_egresos
        )