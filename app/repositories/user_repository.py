from app.database import get_connection

from app.infrastructure.security import (
    verify_password
)


class UserRepository:

    @staticmethod
    def authenticate(
        username,
        password
    ):

        with get_connection() as conn:

            row = conn.execute("""
                SELECT *
                FROM usuarios
                WHERE usuario = ?
                AND activo = 1
            """, (username.strip(),)).fetchone()

            if not row:
                return None

            if not verify_password(
                password,
                row["password_salt"],
                row["password_hash"]
            ):
                return None

            return dict(row)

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
        puede_registrar_egresos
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
                    puede_registrar_egresos
                )
                VALUES(?,?,?,?,?,?,?)
                """,
                (
                    usuario_id,
                    puede_configurar,
                    puede_editar_productos,
                    puede_editar_stock,
                    puede_ver_movimientos,
                    puede_abrir_cerrar_caja,
                    puede_registrar_egresos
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
    def count_users():

        with get_connection() as conn:

            row = conn.execute(
                """
                SELECT COUNT(*) AS total
                FROM usuarios
                """
            ).fetchone()

            return row["total"]