from app.database import get_connection


class BomRepository:

    @staticmethod
    def get_products():

        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT
                    id,
                    nombre
                FROM productos_terminados
                WHERE activo=1
                ORDER BY nombre
                """
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def get_raw_materials():

        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT
                    id,
                    nombre,
                    unidad
                FROM materias_primas
                WHERE activo=1
                ORDER BY nombre
                """
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def get_bom(product_id):

        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT
                    b.*,
                    mp.nombre materia_prima,
                    mp.unidad
                FROM bom b
                JOIN materias_primas mp
                    ON mp.id=b.materia_prima_id
                WHERE b.producto_terminado_id=?
                ORDER BY mp.nombre
                """,
                (product_id,)
            ).fetchall()

            return [dict(r) for r in rows]

    @staticmethod
    def add_component(
        product_id,
        material_id,
        quantity,
        waste,
        notes=""
    ):

        with get_connection() as conn:

            conn.execute(
                """
                INSERT INTO bom(
                    producto_terminado_id,
                    materia_prima_id,
                    cantidad,
                    merma,
                    notas
                )
                VALUES(?,?,?,?,?)
                """,
                (
                    product_id,
                    material_id,
                    quantity,
                    waste,
                    notes
                )
            )

    @staticmethod
    def remove_component(
        bom_id
    ):

        with get_connection() as conn:

            conn.execute(
                """
                DELETE FROM bom
                WHERE id=?
                """,
                (bom_id,)
            )
    
    @staticmethod
    def get_components(product_id):

        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT
                    b.*,
                    mp.nombre materia_prima,
                    mp.stock stock_materia_prima,
                    mp.unidad
                FROM bom b
                JOIN materias_primas mp
                    ON mp.id=b.materia_prima_id
                WHERE b.producto_terminado_id=?
                """,
                (product_id,)
            ).fetchall()

            return [dict(r) for r in rows]
        
    @staticmethod
    def update_component(
        bom_id,
        quantity,
        waste,
        notes=""
    ):

        with get_connection() as conn:

            conn.execute(
                """
                UPDATE bom
                SET
                    cantidad=?,
                    merma=?,
                    notas=?
                WHERE id=?
                """,
                (
                    quantity,
                    waste,
                    notes,
                    bom_id
                )
            )