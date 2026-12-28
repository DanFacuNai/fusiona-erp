from app.database import (
    get_connection
)


class TraceabilityRepository:

    @staticmethod
    def register_material(
        lot_id,
        product_id,
        material_id,
        quantity,
        user=""
    ):
        with get_connection() as conn:

            conn.execute(
                """
                INSERT INTO trazabilidad(
                    lote_id,
                    producto_terminado_id,
                    materia_prima_id,
                    cantidad_consumida,
                    usuario
                )
                VALUES(?,?,?,?,?)
                """,
                (
                    lot_id,
                    product_id,
                    material_id,
                    quantity,
                    user
                )
            )

    @staticmethod
    def get_lot_traceability(
        lot_id
    ):
        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT
                    t.*,
                    mp.nombre material,
                    pt.nombre producto
                FROM trazabilidad t
                JOIN materias_primas mp
                    ON mp.id=t.materia_prima_id
                JOIN productos_terminados pt
                    ON pt.id=t.producto_terminado_id
                WHERE t.lote_id=?
                ORDER BY mp.nombre
                """,
                (lot_id,)
            ).fetchall()

            return [
                dict(r)
                for r in rows
            ]