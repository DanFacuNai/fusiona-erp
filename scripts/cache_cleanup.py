from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parent

print("=" * 60)
print("FUSIONA ERP - LIMPIEZA DE CACHE")
print("=" * 60)

removed = 0

# -------------------------
# __pycache__
# -------------------------

for folder in ROOT.rglob("__pycache__"):
    try:
        shutil.rmtree(folder)
        print(f"[OK] Eliminado: {folder}")
        removed += 1
    except Exception as e:
        print(f"[ERROR] {folder} -> {e}")

# -------------------------
# .pyc
# -------------------------

for file in ROOT.rglob("*.pyc"):
    try:
        file.unlink()
        print(f"[OK] Eliminado: {file}")
        removed += 1
    except Exception as e:
        print(f"[ERROR] {file} -> {e}")

# -------------------------
# archivos temporales
# -------------------------

for pattern in [
    "*.tmp",
    "*.temp",
    "*.bak"
]:
    for file in ROOT.rglob(pattern):
        try:
            file.unlink()
            print(f"[OK] Eliminado: {file}")
            removed += 1
        except Exception as e:
            print(f"[ERROR] {file} -> {e}")

print("-" * 60)
print(f"Elementos eliminados: {removed}")
print("Limpieza finalizada.")
print("-" * 60)

input("Presione ENTER para cerrar...")