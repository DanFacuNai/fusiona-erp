from app.database import get_connection


class SupplierRepository:

    @staticmethod
    def get_all():
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM proveedores
                WHERE activo = 1
                ORDER BY nombre
                """
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def get_by_id(supplier_id):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM proveedores
                WHERE id = ?
                """,
                (supplier_id,)
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def search(search_text=""):
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    id,
                    nombre,
                    telefono,
                    dni_cuit,
                    activo
                FROM proveedores
                WHERE
                    nombre LIKE ?
                    OR COALESCE(telefono,'') LIKE ?
                    OR COALESCE(dni_cuit,'') LIKE ?
                ORDER BY activo DESC,nombre
                """,
                (
                    f"%{search_text}%",
                    f"%{search_text}%",
                    f"%{search_text}%"
                )
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def create(data):
        with get_connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO proveedores(
                    nombre,
                    telefono,
                    email,
                    dni_cuit,
                    direccion,
                    observaciones,
                    activo
                )
                VALUES(?,?,?,?,?,?,1)
                """,
                (
                    data["nombre"],
                    data["telefono"],
                    data["email"],
                    data["dni_cuit"],
                    data["direccion"],
                    data["observaciones"]
                )
            )

            return cur.lastrowid

    @staticmethod
    def update(
        supplier_id,
        data
    ):
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE proveedores
                SET
                    nombre=?,
                    telefono=?,
                    email=?,
                    dni_cuit=?,
                    direccion=?,
                    observaciones=?
                WHERE id=?
                """,
                (
                    data["nombre"],
                    data["telefono"],
                    data["email"],
                    data["dni_cuit"],
                    data["direccion"],
                    data["observaciones"],
                    supplier_id
                )
            )

    @staticmethod
    def set_active(
        supplier_id,
        active
    ):
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE proveedores
                SET activo=?
                WHERE id=?
                """,
                (
                    1 if active else 0,
                    supplier_id
                )
            )