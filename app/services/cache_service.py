from pathlib import Path
import shutil


class CacheService:

    @staticmethod
    def clear():

        root = Path(__file__).resolve().parent.parent.parent

        removed = 0

        # carpetas __pycache__

        for folder in root.rglob("__pycache__"):
            try:
                shutil.rmtree(folder)
                removed += 1
            except Exception:
                pass

        # archivos pyc

        for file in root.rglob("*.pyc"):
            try:
                file.unlink()
                removed += 1
            except Exception:
                pass

        return removed