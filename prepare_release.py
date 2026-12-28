from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parent

RELEASE_NAME = "FUSIONA_1.1.0-beta.1_RELEASE"

RELEASE = ROOT / RELEASE_NAME


def fail(msg):
    print()
    print("=" * 60)
    print("ERROR")
    print("=" * 60)
    print(msg)
    sys.exit(1)


def print_step(text):
    print(text)


def find_unexpected_key_material(directory):
    allowed_public_key = Path("keys") / "license_public_key.pem"
    sensitive_suffixes = {".pem", ".key", ".p12", ".pfx"}
    return [
        path
        for path in Path(directory).rglob("*")
        if path.is_file()
        and path.suffix.lower() in sensitive_suffixes
        and path.relative_to(directory) != allowed_public_key
    ]


def validate_source():
    print_step("[1/5] Validando proyecto...")

    required = [
        ROOT / "main.py",
        ROOT / "requirements-lock.txt",
        ROOT / "INSTALAR_FUSIONA.bat",
        ROOT / "INICIAR_FUSIONA.bat",
        ROOT / "app",
        ROOT / "app" / "keys" / "license_public_key.pem",
        ROOT / "data" / "dashboard_images",
    ]

    missing = [str(x) for x in required if not x.exists()]

    if missing:
        fail("\n".join(missing))

    unexpected_keys = find_unexpected_key_material(ROOT / "app")
    if unexpected_keys:
        fail(
            "Se encontraron claves u otros archivos sensibles dentro de app; "
            "no se copiaran a la Release:\n"
            + "\n".join(str(path) for path in unexpected_keys)
        )

    print("OK\n")


def recreate_release():

    print_step("[2/5] Creando Release...")

    if RELEASE.exists():
        fail(
            f"La carpeta de Release ya existe y no se sobrescribira: {RELEASE}\n"
            "Renombre o mueva la Release anterior antes de generar otra."
        )

    (RELEASE).mkdir()

    (RELEASE / "data").mkdir()

    (RELEASE / "data" / "backups").mkdir()

    (RELEASE / "data" / "dashboard_images").mkdir()

    print("OK\n")


def copy_application():

    print_step("[3/5] Copiando aplicación...")

    shutil.copytree(
        ROOT / "app",
        RELEASE / "app",
        dirs_exist_ok=True
    )

    shutil.copytree(
        ROOT / "data" / "dashboard_images",
        RELEASE / "data" / "dashboard_images",
        dirs_exist_ok=True
    )

    shutil.copy2(
        ROOT / "main.py",
        RELEASE / "main.py"
    )

    shutil.copy2(
        ROOT / "requirements-lock.txt",
        RELEASE / "requirements-lock.txt"
    )

    shutil.copy2(
        ROOT / "INSTALAR_FUSIONA.bat",
        RELEASE / "INSTALAR_FUSIONA.bat"
    )

    shutil.copy2(
        ROOT / "INICIAR_FUSIONA.bat",
        RELEASE / "INICIAR_FUSIONA.bat"
    )

    instructions = """FUSIONA ERP - ACTUALIZACION PARA PC TESTER

Esta Release contiene la aplicacion y sus dependencias, pero no contiene
fusiona.db. La base de datos con los productos, movimientos y credenciales
debe trasladarse desde la PC tester.

ORDEN DE INSTALACION
1. Cerrar FUSIONA en la PC tester.
2. Copiar fusiona.db desde la instalacion anterior y conservar una copia
   de seguridad independiente antes de trasladarla.
3. Copiar esta carpeta de Release a la ubicacion de la nueva instalacion.
4. Ejecutar INSTALAR_FUSIONA.bat para crear un .venv nuevo e instalar las
   dependencias.
5. Copiar la fusiona.db respaldada a la carpeta raiz de esta Release,
   junto a main.py, INSTALAR_FUSIONA.bat e INICIAR_FUSIONA.bat.
6. Confirmar que el archivo se llame exactamente fusiona.db y que no se
   hayan copiado archivos -wal, -shm o -journal de una aplicacion abierta.
7. Solo despues de copiar la base, ejecutar INICIAR_FUSIONA.bat.

No iniciar FUSIONA antes de copiar la base del tester: si falta, el programa
puede crear una base vacia. No reemplazar fusiona.db con una base incluida
en otra carpeta o Release. El .venv es independiente de los datos y puede
recrearse sin afectar la base.
"""
    (RELEASE / "INSTRUCCIONES_PC_TESTER.txt").write_text(
        instructions,
        encoding="utf-8",
    )

    print("OK\n")


def remove_cache():

    print_step("[4/5] Limpiando cache...")

    for folder in RELEASE.rglob(
        "__pycache__"
    ):
        shutil.rmtree(
            folder,
            ignore_errors=True
        )

    for file in RELEASE.rglob(
        "*.pyc"
    ):
        try:
            file.unlink()
        except Exception:
            pass

    print("OK\n")


def validate_release():

    print_step("[5/5] Validando Release...")

    required = [
        "main.py",
        "requirements-lock.txt",
        "INSTALAR_FUSIONA.bat",
        "INICIAR_FUSIONA.bat",
        "INSTRUCCIONES_PC_TESTER.txt",
        "app/keys/license_public_key.pem",
    ]
    missing = [
        name
        for name in required
        if not (RELEASE / name).is_file()
    ]
    if missing:
        fail(
            "Faltan archivos requeridos en la Release: "
            + ", ".join(missing)
        )

    database_files = [
        path
        for path in RELEASE.rglob("*")
        if path.is_file()
        and (
            path.name.lower().startswith("fusiona.db")
            or path.suffix.lower() in {".db", ".sqlite", ".sqlite3"}
            or path.name.lower().endswith(("-wal", "-shm", "-journal"))
        )
    ]
    if database_files:
        fail(
            "La Release contiene archivos de base de datos; se cancela: "
            + ", ".join(str(path.relative_to(RELEASE)) for path in database_files)
        )

    unexpected_keys = find_unexpected_key_material(RELEASE / "app")
    if unexpected_keys:
        fail(
            "La Release contiene material de claves no permitido; se cancela: "
            + ", ".join(
                str(path.relative_to(RELEASE))
                for path in unexpected_keys
            )
        )

    print("OK\n")


def main():

    print("=" * 60)
    print("FUSIONA ERP")
    print("PREPARACION RELEASE PARA PC TESTER")
    print("=" * 60)
    print()

    validate_source()
    recreate_release()
    copy_application()
    remove_cache()
    validate_release()

    print("=" * 60)
    print("RELEASE GENERADA CORRECTAMENTE")
    print("=" * 60)
    print(RELEASE)
    print()
    print("La Release no incluye fusiona.db.")
    print("Tras instalar el .venv, copie la base del tester a esta carpeta.")


if __name__ == "__main__":
    main()
