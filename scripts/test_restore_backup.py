from app.services.backup_service import BackupService

backups = BackupService.list_backups()

print("\nBACKUPS DISPONIBLES:\n")

for i, backup in enumerate(backups, start=1):
    print(f"{i} - {backup}")

if not backups:
    print("No existen backups")
    quit()

print("\nRestaurando backup más reciente...")

BackupService.restore_backup(backups[0])

print("RESTAURACIÓN COMPLETADA")