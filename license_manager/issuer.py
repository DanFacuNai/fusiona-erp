import base64
import json
import os
import re
import secrets
from datetime import date
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from app.services.license_service_v2 import LicenseServiceV2
from app.services.licensing_service import LicensingService


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PUBLIC_KEY_PATH = PROJECT_ROOT / "app" / "keys" / "license_public_key.pem"
INSTALLATION_ID_PATTERN = re.compile(r"^FUSIONA-AR-[A-F0-9]{8}$")


def default_private_key_path():
    data_directory = os.environ.get("LOCALAPPDATA")
    if data_directory:
        base = Path(data_directory)
    else:
        base = Path.home() / ".local" / "share"
    return base / "FUSIONA" / "License Manager" / "license_private_key.pem"


def _is_inside(path, directory):
    try:
        return os.path.commonpath(
            (str(path.resolve()), str(directory.resolve()))
        ) == str(directory.resolve())
    except ValueError:
        return False


def _validate_private_key_path(private_key_path):
    path = Path(private_key_path)
    if _is_inside(path, PROJECT_ROOT):
        raise ValueError(
            "La clave privada debe guardarse fuera de la carpeta del proyecto."
        )
    return path


def generate_signing_key(private_key_path, public_key_path, passphrase):
    private_path = _validate_private_key_path(private_key_path)
    public_path = Path(public_key_path)
    if len(passphrase) < 12:
        raise ValueError("La contraseña de la clave debe tener al menos 12 caracteres.")
    if private_path.exists():
        raise FileExistsError(f"La clave privada ya existe: {private_path}")
    if public_path.exists():
        raise FileExistsError(f"La clave pública ya existe: {public_path}")

    private_key = Ed25519PrivateKey.generate()
    private_bytes = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.BestAvailableEncryption(passphrase),
    )
    public_bytes = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    private_path.parent.mkdir(parents=True, exist_ok=True)
    public_path.parent.mkdir(parents=True, exist_ok=True)
    with private_path.open("xb") as key_file:
        key_file.write(private_bytes)
    if os.name != "nt":
        private_path.chmod(0o600)
    try:
        with public_path.open("xb") as key_file:
            key_file.write(public_bytes)
    except OSError:
        private_path.unlink()
        raise

    return private_path, public_path


def _load_private_key(private_key_path, passphrase):
    path = _validate_private_key_path(private_key_path)
    try:
        key = serialization.load_pem_private_key(
            path.read_bytes(),
            password=passphrase,
        )
    except (OSError, TypeError, ValueError) as exc:
        raise ValueError(
            "No se pudo abrir la clave privada. Verificá la ruta y la contraseña."
        ) from exc
    if not isinstance(key, Ed25519PrivateKey):
        raise ValueError("La clave privada debe usar Ed25519.")
    return key


def _verify_public_key_matches(private_key, public_key_path):
    public_path = Path(public_key_path)
    try:
        public_key = serialization.load_pem_public_key(public_path.read_bytes())
    except (OSError, ValueError) as exc:
        raise ValueError(
            f"No se pudo leer la clave pública del beta: {public_path}"
        ) from exc
    if not isinstance(public_key, Ed25519PublicKey):
        raise ValueError("La clave pública del beta debe usar Ed25519.")

    expected_bytes = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    actual_bytes = public_key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    if not secrets.compare_digest(expected_bytes, actual_bytes):
        raise ValueError(
            "La clave privada no corresponde a la clave pública del beta."
        )


def build_license_document(
    private_key_path,
    passphrase,
    installation_id,
    plan,
    public_key_path=PUBLIC_KEY_PATH,
    expires=None,
    perpetual=False,
    license_id=None,
):
    installation_id = installation_id.strip().upper()
    if not INSTALLATION_ID_PATTERN.fullmatch(installation_id):
        raise ValueError(
            "El ID debe tener el formato FUSIONA-AR- seguido de 8 caracteres hexadecimales."
        )
    if perpetual == (expires is not None):
        raise ValueError(
            "Elegí exactamente una opción: licencia perpetua o fecha de vencimiento."
        )

    normalized_plan = LicensingService.validate_plan(plan)
    if expires is not None:
        try:
            expiry_date = date.fromisoformat(expires)
        except (TypeError, ValueError) as exc:
            raise ValueError(
                "La fecha de vencimiento debe tener formato AAAA-MM-DD."
            ) from exc
        if expiry_date < date.today():
            raise ValueError("La fecha de vencimiento no puede estar en el pasado.")
        expiry_value = expiry_date.isoformat()
    else:
        expiry_value = None

    private_key = _load_private_key(private_key_path, passphrase)
    _verify_public_key_matches(private_key, public_key_path)

    resolved_license_id = license_id or (
        f"LIC-{date.today():%Y%m%d}-{secrets.token_hex(4).upper()}"
    )
    if not isinstance(resolved_license_id, str) or not resolved_license_id.strip():
        raise ValueError("El ID de licencia no puede estar vacío.")

    payload = {
        "license_id": resolved_license_id.strip(),
        "installation_id": installation_id,
        "plan": normalized_plan,
        "vigencia_hasta": expiry_value,
    }
    if perpetual:
        payload["perpetual"] = True

    signature = private_key.sign(LicenseServiceV2.canonical_payload(payload))
    return {
        **payload,
        "signature": base64.b64encode(signature).decode("ascii"),
    }


def write_license_file(document, output_path):
    output = Path(output_path)
    if output.suffix.lower() != ".fusionalic":
        raise ValueError("El archivo de salida debe tener extensión .fusionalic.")

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8", newline="\n") as license_file:
        json.dump(document, license_file, ensure_ascii=False, indent=2)
        license_file.write("\n")
    return output
