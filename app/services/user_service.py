from app.repositories.user_repository import (
    UserRepository
)
from app.services.licensing_service import (
    LicensingService
)
from app.services.license_service_v2 import LicenseServiceV2

class UserService:

    @staticmethod
    def authenticate(
        username,
        password
    ):
        user = UserRepository.authenticate(
            username,
            password
        )
        return LicenseServiceV2.apply_to_user(user)

    @staticmethod
    def get_by_username(
        username
    ):
        return UserRepository.get_by_username(
            username
        )

    @staticmethod
    def get_legacy_license(user_id):
        return UserRepository.get_legacy_license(user_id)
        
    @staticmethod
    def can_manage_permissions(user):

        if not user:
            return False

        return (
            user.get("rol") == "dueno"
        )
        
    @staticmethod
    def get_permissions(user_id):
        return UserRepository.get_permissions(
            user_id
        )

    @staticmethod
    def get_plan(user):
        return LicensingService.get_default_plan_for_user(
            user
        )

    @staticmethod
    def get_license_status(user):
        if not user:
            return "ACTIVA"

        lic = user.get("licencia", {})
        return lic.get("estado", "ACTIVA")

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
        current_user,
        usuario_id,

        puede_configurar,

        puede_editar_productos,
        puede_editar_stock,
        puede_ver_movimientos,
        puede_abrir_cerrar_caja,
        puede_registrar_egresos,

        puede_administrar_clientes,
        puede_administrar_proveedores,
        puede_administrar_compras,
        puede_administrar_cuentas_corrientes,
        puede_administrar_depositos,
        puede_producir
    ):

        if not UserService.can_manage_permissions(
            current_user
        ):
            raise PermissionError(
                "Solo el dueño puede modificar permisos."
            )

        UserRepository.save_permissions(
            usuario_id,

            puede_configurar,

            puede_editar_productos,
            puede_editar_stock,
            puede_ver_movimientos,
            puede_abrir_cerrar_caja,
            puede_registrar_egresos,

            puede_administrar_clientes,
            puede_administrar_proveedores,
            puede_administrar_compras,
            puede_administrar_cuentas_corrientes,
            puede_administrar_depositos,
            puede_producir
        )