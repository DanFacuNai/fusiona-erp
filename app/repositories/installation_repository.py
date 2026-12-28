from app.database import get_connection


class InstallationRepository:

    @staticmethod
    def get_installation_id():
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT valor
                FROM configuracion
                WHERE clave = 'installation_id'
                """
            ).fetchone()
            return row["valor"] if row else None

    @staticmethod
    def get_or_create_installation_id(candidate_id):
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO configuracion(clave, valor)
                VALUES ('installation_id', ?)
                ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor
                WHERE configuracion.valor IS NULL
                   OR TRIM(configuracion.valor) = ''
                """,
                (candidate_id,)
            )
            row = conn.execute(
                """
                SELECT valor
                FROM configuracion
                WHERE clave = 'installation_id'
                """,
            ).fetchone()

            return row["valor"]