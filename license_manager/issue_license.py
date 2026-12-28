import argparse
import getpass
import sys
from pathlib import Path

from license_manager.issuer import (
    PUBLIC_KEY_PATH,
    build_license_document,
    default_private_key_path,
    generate_signing_key,
    write_license_file,
)


def build_parser():
    parser = argparse.ArgumentParser(
        description="Generador offline de licencias firmadas FUSIONA."
    )
    commands = parser.add_subparsers(dest="command", required=True)

    keygen = commands.add_parser(
        "init-key",
        help="Crear la clave privada local y exportar la clave pública para el beta.",
    )
    keygen.add_argument(
        "--private-key",
        type=Path,
        default=default_private_key_path(),
        help="Ruta externa al repositorio para guardar la clave privada cifrada.",
    )
    keygen.add_argument(
        "--public-key",
        type=Path,
        default=PUBLIC_KEY_PATH,
        help="Ruta de la clave pública que se incluirá en el beta.",
    )

    issue = commands.add_parser("issue", help="Emitir un archivo .fusionalic.")
    issue.add_argument("--installation-id", required=True)
    issue.add_argument(
        "--plan",
        required=True,
        choices=("GRATUITO", "NEGOCIO", "INTEGRAL"),
    )
    vigency = issue.add_mutually_exclusive_group(required=True)
    vigency.add_argument(
        "--perpetual",
        action="store_true",
        help="Emitir una licencia sin fecha de vencimiento.",
    )
    vigency.add_argument(
        "--expires",
        help="Fecha de vencimiento con formato AAAA-MM-DD.",
    )
    issue.add_argument("--output", required=True, type=Path)
    issue.add_argument(
        "--license-id",
        help="ID de licencia opcional; por defecto se genera automáticamente.",
    )
    issue.add_argument(
        "--private-key",
        type=Path,
        default=default_private_key_path(),
    )
    issue.add_argument("--public-key", type=Path, default=PUBLIC_KEY_PATH)
    return parser


def _read_passphrase(confirm=False):
    passphrase = getpass.getpass("Contraseña de la clave privada: ").encode("utf-8")
    if confirm:
        confirmation = getpass.getpass("Repetí la contraseña: ").encode("utf-8")
        if passphrase != confirmation:
            raise ValueError("Las contraseñas no coinciden.")
    return passphrase


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.command == "init-key":
            private_path = args.private_key.resolve()
            public_path = args.public_key.resolve()
            generate_signing_key(
                private_path,
                public_path,
                _read_passphrase(confirm=True),
            )
            print(f"Clave privada cifrada guardada fuera del proyecto: {private_path}")
            print(f"Clave pública del beta creada: {public_path}")
            print(
                "Incluí la clave pública en cada beta nuevo; nunca distribuyas "
                "ni agregues al repositorio la clave privada."
            )
            return 0

        document = build_license_document(
            args.private_key,
            _read_passphrase(),
            args.installation_id,
            args.plan,
            public_key_path=args.public_key,
            expires=args.expires,
            perpetual=args.perpetual,
            license_id=args.license_id,
        )
        output = write_license_file(document, args.output)
        print(f"Licencia {document['license_id']} emitida para {document['installation_id']}.")
        print(f"Plan: {document['plan']}")
        print(
            "Vigencia: sin vencimiento"
            if document.get("perpetual")
            else f"Vigencia hasta: {document['vigencia_hasta']}"
        )
        print(f"Archivo: {output.resolve()}")
        return 0
    except (FileExistsError, OSError, ValueError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
