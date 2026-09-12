from app.database import get_connection


class RawMaterialRepository:

    @staticmethod
    def get_all():
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM materias_primas
                ORDER BY nombre
                """
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def get_active():
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM materias_primas
                WHERE activo = 1
                ORDER BY nombre
                """
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def get_by_id(material_id):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM materias_primas
                WHERE id = ?
                """,
                (material_id,)
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def get_by_code(code):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM materias_primas
                WHERE codigo = ?
                """,
                (code,)
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def create(data):
        with get_connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO materias_primas(
                    codigo,
                    nombre,
                    categoria,
                    unidad,
                    costo_promedio,
                    costo_ultimo,
                    stock,
                    stock_minimo,
                    notas
                )
                VALUES(?,?,?,?,?,?,?,?,?)
                """,
                (
                    data["codigo"],
                    data["nombre"],
                    data["categoria"],
                    data["unidad"],
                    data.get("costo_promedio", 0),
                    data.get("costo_ultimo", 0),
                    data.get("stock", 0),
                    data.get("stock_minimo", 0),
                    data.get("notas", "")
                )
            )

            return cur.lastrowid

    @staticmethod
    def update(material_id, data):
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE materias_primas
                SET
                    codigo=?,
                    nombre=?,
                    categoria=?,
                    unidad=?,
                    stock_minimo=?,
                    notas=?
                WHERE id=?
                """,
                (
                    data["codigo"],
                    data["nombre"],
                    data["categoria"],
                    data["unidad"],
                    data["stock_minimo"],
                    data["notas"],
                    material_id
                )
            )

    @staticmethod
    def set_active(material_id, active):
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE materias_primas
                SET activo = ?
                WHERE id = ?
                """,
                (
                    1 if active else 0,
                    material_id
                )
            )

    @staticmethod
    def update_stock(material_id, stock):
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE materias_primas
                SET stock = ?
                WHERE id = ?
                """,
                (
                    stock,
                    material_id
                )
            )

    @staticmethod
    def update_costs(
        material_id,
        costo_promedio,
        costo_ultimo
    ):
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE materias_primas
                SET
                    costo_promedio=?,
                    costo_ultimo=?
                WHERE id=?
                """,
                (
                    costo_promedio,
                    costo_ultimo,
                    material_id
                )
            )

    @staticmethod
    def register_movement(
        material_id,
        movement_type,
        quantity,
        stock_before,
        stock_after,
        cost=0,
        reference="",
        observation="",
        user=""
    ):
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO movimientos_materia_prima(
                    materia_prima_id,
                    tipo,
                    cantidad,
                    stock_anterior,
                    stock_nuevo,
                    costo_unitario,
                    referencia,
                    observacion,
                    usuario
                )
                VALUES(?,?,?,?,?,?,?,?,?)
                """,
                (
                    material_id,
                    movement_type,
                    quantity,
                    stock_before,
                    stock_after,
                    cost,
                    reference,
                    observation,
                    user
                )
            )

    @staticmethod
    def get_movements(material_id):
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM movimientos_materia_prima
                WHERE materia_prima_id=?
                ORDER BY id DESC
                LIMIT 200
                """,
                (material_id,)
            ).fetchall()

            return [dict(r) for r in rows]