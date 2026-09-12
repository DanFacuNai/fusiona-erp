from app.database import get_connection


class ClientRepository:

    @staticmethod
    def get_all():
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM clientes
                WHERE activo = 1
                ORDER BY nombre
                """
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def search(text=""):
        text = text.strip()

        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    id,
                    nombre,
                    telefono,
                    email,
                    dni_cuit,
                    activo
                FROM clientes
                WHERE nombre LIKE ?
                OR COALESCE(telefono,'') LIKE ?
                OR COALESCE(dni_cuit,'') LIKE ?
                OR COALESCE(email,'') LIKE ?
                ORDER BY activo DESC, nombre
                """,
                (
                    f"%{text}%",
                    f"%{text}%",
                    f"%{text}%",
                    f"%{text}%"
                )
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def get_by_id(client_id):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM clientes
                WHERE id = ?
                """,
                (client_id,)
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def create(data):
        with get_connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO clientes(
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
    def update(client_id, data):
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE clientes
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
                    client_id
                )
            )

    @staticmethod
    def set_active(client_id, active):
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE clientes
                SET activo=?
                WHERE id=?
                """,
                (
                    1 if active else 0,
                    client_id
                )
            )