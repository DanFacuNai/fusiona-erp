from app.database import get_connection


class TaskRepository:

    @staticmethod
    def get_tasks(
        status,
        search_text
    ):

        where = []
        params = []

        if status == "Pendientes":
            where.append(
                "estado='pendiente'"
            )

        elif status == "Resueltas":
            where.append(
                "estado='resuelta'"
            )

        if search_text:

            where.append(
                "(titulo LIKE ? OR COALESCE(descripcion,'') LIKE ?)"
            )

            params.extend(
                [
                    f"%{search_text}%",
                    f"%{search_text}%"
                ]
            )

        clause = (
            " WHERE " + " AND ".join(where)
            if where
            else ""
        )

        with get_connection() as conn:

            rows = conn.execute(
                f"""
                SELECT
                    id,
                    tipo,
                    titulo,
                    descripcion,
                    estado,
                    origen_usuario,
                    referencia,
                    codigo_barras,
                    fecha_creacion
                FROM tareas
                {clause}
                ORDER BY
                    CASE
                        WHEN estado='pendiente'
                        THEN 0
                        ELSE 1
                    END,
                    id DESC
                """,
                params
            ).fetchall()

            return [
                dict(r)
                for r in rows
            ]

    @staticmethod
    def get_by_id(task_id):

        with get_connection() as conn:

            row = conn.execute(
                """
                SELECT *
                FROM tareas
                WHERE id=?
                """,
                (task_id,)
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def resolve(
        task_id,
        username
    ):

        with get_connection() as conn:

            conn.execute(
                """
                UPDATE tareas
                SET estado='resuelta',
                    resuelto_por=?,
                    fecha_resolucion=CURRENT_TIMESTAMP
                WHERE id=?
                """,
                (
                    username,
                    task_id
                )
            )

    @staticmethod
    def delete(
        task_id
    ):

        with get_connection() as conn:

            conn.execute(
                """
                DELETE FROM tareas
                WHERE id=?
                """,
                (task_id,)
            )