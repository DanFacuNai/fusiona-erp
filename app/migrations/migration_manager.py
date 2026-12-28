from datetime import datetime

from app.migrations.versions import m001_baseline


class MigrationError(Exception):
    pass


class DatabaseVersionError(MigrationError):
    pass


class MigrationManager:
    MIGRATIONS = [
        m001_baseline,
    ]

    CURRENT_SCHEMA_VERSION = max(
        migration.VERSION
        for migration in MIGRATIONS
    )

    @staticmethod
    def ensure_migration_table(connection):
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                applied_at TEXT NOT NULL
            )
            """
        )

    @staticmethod
    def get_current_version(connection):
        row = connection.execute(
            """
            SELECT COALESCE(MAX(version), 0)
            FROM schema_migrations
            """
        ).fetchone()

        if row is None:
            return 0

        return int(row[0] or 0)

    @classmethod
    def validate_database_version(cls, connection):
        current_version = cls.get_current_version(
            connection
        )

        if current_version > cls.CURRENT_SCHEMA_VERSION:
            raise DatabaseVersionError(
                "Database schema is newer than this "
                "FUSIONA version. "
                f"Database schema: {current_version}. "
                f"Supported schema: "
                f"{cls.CURRENT_SCHEMA_VERSION}."
            )

    @classmethod
    def get_pending_migrations(cls, connection):
        current_version = cls.get_current_version(
            connection
        )

        return [
            migration
            for migration in cls.MIGRATIONS
            if migration.VERSION > current_version
        ]

    @staticmethod
    def register_migration(
        connection,
        migration,
    ):
        connection.execute(
            """
            INSERT INTO schema_migrations (
                version,
                name,
                applied_at
            )
            VALUES (?, ?, ?)
            """,
            (
                migration.VERSION,
                migration.NAME,
                datetime.now().isoformat(
                    sep=" ",
                    timespec="seconds",
                ),
            ),
        )

    @classmethod
    def migrate(cls, connection):
        cls.ensure_migration_table(connection)
        cls.validate_database_version(connection)

        pending = cls.get_pending_migrations(
            connection
        )

        if not pending:
            connection.commit()
            return []

        applied = []

        try:
            for migration in pending:
                migration.upgrade(connection)

                cls.register_migration(
                    connection,
                    migration,
                )

                applied.append(
                    {
                        "version": migration.VERSION,
                        "name": migration.NAME,
                    }
                )

            connection.commit()

        except Exception as exc:
            connection.rollback()

            raise MigrationError(
                "Database migration failed: "
                f"{exc}"
            ) from exc

        return applied
