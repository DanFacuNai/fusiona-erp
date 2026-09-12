from app.database import get_connection


class DiagnosticRepository:

    @staticmethod
    def get_tables():

        with get_connection() as conn:

            rows = conn.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type='table'
                """
            ).fetchall()

            return {
                row["name"]
                for row in rows
            }