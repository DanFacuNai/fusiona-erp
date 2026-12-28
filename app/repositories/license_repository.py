from app.database import get_connection


class LicenseRepository:

    @staticmethod
    def get_by_installation(
        installation_id
    ):
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM licencias
                WHERE installation_id = ?
                ORDER BY id DESC
                LIMIT 1
                """,
                (installation_id,)
            ).fetchone()

            return dict(row) if row else None

    @staticmethod
    def apply_signed_license(payload, signed_payload, signature):
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE licencias
                SET estado = 'TRANSFERIDA'
                WHERE installation_id = ?
                  AND estado NOT IN ('TRANSFERIDA', 'VENCIDA')
                """,
                (payload["installation_id"],)
            )
            conn.execute(
                """
                INSERT INTO licencias(
                    license_id,
                    installation_id,
                    plan,
                    estado,
                    vigencia_desde,
                    vigencia_hasta,
                    fecha_emision,
                    emitida_por,
                    observaciones,
                    signed_payload,
                    firma
                )
                VALUES(?,?,?,?,?,?,CURRENT_TIMESTAMP,?,?,?,?)
                ON CONFLICT(license_id) DO UPDATE SET
                    installation_id = excluded.installation_id,
                    plan = excluded.plan,
                    estado = excluded.estado,
                    vigencia_desde = excluded.vigencia_desde,
                    vigencia_hasta = excluded.vigencia_hasta,
                    signed_payload = excluded.signed_payload,
                    firma = excluded.firma
                """,
                (
                    payload["license_id"],
                    payload["installation_id"],
                    payload["plan"],
                    payload.get("estado", "ACTIVA"),
                    payload.get("vigencia_desde", ""),
                    payload.get("vigencia_hasta") or "",
                    "LICENSE MANAGER FUSIONA",
                    None,
                    signed_payload,
                    signature
                )
            )

    @staticmethod
    def get_by_license_id(
        license_id
    ):
        with get_connection() as conn:

            row = conn.execute(
                """
                SELECT *
                FROM licencias
                WHERE license_id = ?
                """,
                (license_id,)
            ).fetchone()

            return dict(row) if row else None