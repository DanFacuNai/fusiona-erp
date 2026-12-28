from app.database import get_connection

from app.infrastructure.security import (
    verify_password
)
from app.services.licensing_service import (
    LicensingService
)


class UserRepository:

    @staticmethod
    def authenticate(
        username,
        password
    ):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM usuarios
                WHERE usuario = ?
                AND activo = 1
                """,
                (username.strip(),)
            ).fetchone()

            if not row:
                return None

            if not verify_password(
                password,
                row["password_salt"],
                row["password_hash"]
            ):
                return None

            user = dict(row)

            permissions = conn.execute(
                """
                SELECT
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

                FROM permisos_usuario
                WHERE usuario_id = ?
                """,
                (user["id"],)
            ).fetchone()

            if permissions:
                user["permisos"] = dict(permissions)
            else:
                user["permisos"] = {
                    "puede_configurar": 0,

                    "puede_editar_productos": 0,
                    "puede_editar_stock": 0,
                    "puede_ver_movimientos": 0,
                    "puede_abrir_cerrar_caja": 0,
                    "puede_registrar_egresos": 0,

                    "puede_administrar_clientes": 0,
                    "puede_administrar_proveedores": 0,
                    "puede_administrar_compras": 0,
                    "puede_administrar_cuentas_corrientes": 0,
                    "puede_administrar_depositos": 0,
                    "puede_producir": 0
                }

            plan = "GRATUITO"
            vigencia_hasta = None
            estado = "ACTIVA"

            license_row = conn.execute(
                """
                SELECT
                    plan_licencia,
                    licencia_estado,
                    licencia_vigencia_hasta
                FROM permisos_usuario
                WHERE usuario_id = ?
                """,
                (user["id"],)
            ).fetchone()

            if license_row:
                plan = license_row["plan_licencia"] or "GRATUITO"
                estado = license_row["licencia_estado"] or "ACTIVA"
                vigencia_hasta = license_row["licencia_vigencia_hasta"]

            user["plan"] = LicensingService.normalize_plan(plan)
            user["licencia"] = LicensingService.build_license_snapshot(
                user["plan"],
                vigencia_hasta=vigencia_hasta,
                estado=estado
            )
            return user

    @staticmethod
    def get_by_id(user_id):

        with get_connection() as conn:

            row = conn.execute("""
                SELECT *
                FROM usuarios
                WHERE id = ?
            """, (user_id,)).fetchone()

            return dict(row) if row else None

    @staticmethod
    def get_all():

        with get_connection() as conn:

            rows = conn.execute("""
                SELECT *
                FROM usuarios
                ORDER BY usuario
            """).fetchall()

            return [dict(r) for r in rows]
        
    @staticmethod
    def create(
        usuario,
        nombre,
        rol,
        password_salt,
        password_hash
    ):

        with get_connection() as conn:

            cur = conn.execute(
                """
                INSERT INTO usuarios(
                    usuario,
                    nombre,
                    rol,
                    password_salt,
                    password_hash
                )
                VALUES(?,?,?,?,?)
                """,
                (
                    usuario,
                    nombre,
                    rol,
                    password_salt,
                    password_hash
                )
            )

            return cur.lastrowid


    @staticmethod
    def save_permissions(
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

        with get_connection() as conn:

            conn.execute(
                """
                INSERT OR REPLACE INTO permisos_usuario(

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
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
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
            )

    @staticmethod
    def get_by_username(username):

        with get_connection() as conn:

            row = conn.execute(
                """
                SELECT *
                FROM usuarios
                WHERE usuario = ?
                """,
                (username,)
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def get_legacy_license(usuario_id):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT
                    plan_licencia,
                    licencia_estado,
                    licencia_vigencia_desde,
                    licencia_vigencia_hasta
                FROM permisos_usuario
                WHERE usuario_id = ?
                """,
                (usuario_id,),
            ).fetchone()
            if not row:
                return None

            return {
                "usuario_id": usuario_id,
                "plan": row["plan_licencia"] or "GRATUITO",
                "estado": row["licencia_estado"] or "ACTIVA",
                "vigencia_desde": row["licencia_vigencia_desde"],
                "vigencia_hasta": row["licencia_vigencia_hasta"],
            }
        
    @staticmethod
    def get_permissions(user_id):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT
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

                FROM permisos_usuario
                WHERE usuario_id = ?
                """,
                (user_id,)
            ).fetchone()

            if not row:
                return {
                    "puede_configurar": 0,

                    "puede_editar_productos": 0,
                    "puede_editar_stock": 0,
                    "puede_ver_movimientos": 0,
                    "puede_abrir_cerrar_caja": 0,
                    "puede_registrar_egresos": 0,

                    "puede_administrar_clientes": 0,
                    "puede_administrar_proveedores": 0,
                    "puede_administrar_compras": 0,
                    "puede_administrar_cuentas_corrientes": 0,
                    "puede_administrar_depositos": 0,
                    "puede_producir": 0
                }

            return dict(row)

    @staticmethod
    def count_users():

        with get_connection() as conn:

            row = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM usuarios
                """
            ).fetchone()

            return row["total"]