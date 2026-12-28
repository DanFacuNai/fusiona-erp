import argparse
import sys
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1]
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from app.services.user_service import UserService
from app.services.licensing_service import LicensingService


def build_parser():
    parser = argparse.ArgumentParser(
        description="Consulta de licencias heredadas de FUSIONA ERP"
    )
    parser.add_argument("--username", required=True)
    return parser


def main():
    args = build_parser().parse_args()
    user = UserService.get_by_username(args.username)
    if not user:
        print(f"Usuario no encontrado: {args.username}")
        return 1

    license_info = user.get("licencia") or {}
    if not license_info:
        legacy = UserService.get_legacy_license(user["id"])
        if legacy:
            license_info = LicensingService.build_license_snapshot(
                legacy["plan"],
                legacy["vigencia_hasta"],
                legacy["estado"],
            )
    print("Usuario:", user.get("usuario", args.username))
    print("Plan heredado:", license_info.get("plan", "GRATUITO"))
    print("Estado heredado:", license_info.get("estado", "ACTIVA"))
    print("Vigencia hasta:", license_info.get("vigencia_hasta", "-"))
    print(
        "Esta herramienta es de solo consulta. "
        "La emisión y administración se trasladan a LICENSE MANAGER FUSIONA."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
