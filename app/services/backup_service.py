import shutil
from datetime import datetime
from pathlib import Path

from app.database import DB_PATH
from app.services.audit_service import AuditService


class BackupService:

    BACKUP_DIR = Path("data/backups")
    MAX_BACKUPS = 30

    @classmethod
    def create_backup(cls):
        try:
            if not DB_PATH.exists():
                return False

            cls.BACKUP_DIR.mkdir(parents=True, exist_ok=True)

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

            backup_file = (
                cls.BACKUP_DIR /
                f"verdugest_backup_{timestamp}.db"
            )

            shutil.copy2(DB_PATH, backup_file)

            cls.cleanup_old_backups()

            AuditService.log(
                None,
                "BACKUP_CREATED",
                "Backup",
                str(backup_file)
            )

            return True

        except Exception as e:

            AuditService.log(
                None,
                "BACKUP_FAILED",
                "Backup",
                str(e)
            )

            return False

    @classmethod
    def cleanup_old_backups(cls):
        backups = sorted(
            cls.BACKUP_DIR.glob("*.db"),
            key=lambda p: p.stat().st_mtime,
            reverse=True
        )

        for backup in backups[cls.MAX_BACKUPS:]:
            try:
                backup.unlink()
            except Exception:
                pass

    @classmethod
    def list_backups(cls):
        cls.BACKUP_DIR.mkdir(parents=True, exist_ok=True)

        return sorted(
            cls.BACKUP_DIR.glob("*.db"),
            key=lambda p: p.stat().st_mtime,
            reverse=True
        )

    @classmethod
    def restore_backup(cls, backup_file):

        backup_file = Path(backup_file)

        if not backup_file.exists():
            raise FileNotFoundError(
                f"No existe el backup: {backup_file}"
            )

        if DB_PATH.exists():

            emergency_backup = (
                cls.BACKUP_DIR /
                f"pre_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
            )

            shutil.copy2(DB_PATH, emergency_backup)

        shutil.copy2(backup_file, DB_PATH)

        AuditService.log(
            None,
            "BACKUP_RESTORED",
            "Backup",
            str(backup_file)
        )

        return True
