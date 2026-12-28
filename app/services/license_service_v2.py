import base64
import json
import os
from datetime import date
from pathlib import Path

from app.repositories.license_repository import LicenseRepository
from app.services.installation_service import InstallationService
from app.services.licensing_service import LicensingService


class LicenseServiceV2:
    PUBLIC_KEY_ENV = "FUSIONA_LICENSE_PUBLIC_KEY"
    PUBLIC_KEY_PATH = (
        Path(__file__).resolve().parents[1]
        / "keys"
        / "license_public_key.pem"
    )

    @staticmethod
    def canonical_payload(payload):
        return json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")

    @staticmethod
    def _load_public_key():
        try:
            from cryptography.hazmat.primitives import serialization
            from cryptography.hazmat.primitives.asymmetric.ed25519 import (
                Ed25519PublicKey,
            )
        except ImportError as exc:
            raise RuntimeError(
                "Falta la dependencia cryptography para validar licencias."
            ) from exc

        key_path = Path(
            os.environ.get(
                LicenseServiceV2.PUBLIC_KEY_ENV,
                str(LicenseServiceV2.PUBLIC_KEY_PATH),
            )
        )
        if not key_path.is_file():
            raise FileNotFoundError(
                "No se configuró la clave pública de licencias FUSIONA."
            )

        key = serialization.load_pem_public_key(key_path.read_bytes())
        if not isinstance(key, Ed25519PublicKey):
            raise ValueError("La clave pública de licencia no es Ed25519.")
        return key

    @staticmethod
    def verify_license_document(document, expected_installation_id=None):
        if not isinstance(document, dict):
            raise ValueError("El archivo de licencia debe contener un objeto JSON.")

        signature_value = document.get("signature")
        payload = {
            key: value
            for key, value in document.items()
            if key != "signature"
        }
        required = {
            "license_id",
            "installation_id",
            "plan",
            "vigencia_hasta",
        }
        missing = required.difference(payload)
        if missing:
            raise ValueError(
                "Faltan campos requeridos en la licencia: "
                + ", ".join(sorted(missing))
            )
        if any(
            not isinstance(payload[field], str) or not payload[field].strip()
            for field in ("license_id", "installation_id")
        ):
            raise ValueError("La licencia contiene identificadores vacíos.")
        if not isinstance(signature_value, str) or not signature_value:
            raise ValueError("El archivo no contiene una firma digital.")

        payload["plan"] = LicensingService.validate_plan(payload["plan"])
        if "estado" in payload:
            payload["estado"] = str(payload["estado"]).strip().upper()
            if payload["estado"] not in {
                "ACTIVA",
                "PREAVISO",
                "VENCIDA",
                "SUSPENDIDA",
                "TRANSFERIDA",
            }:
                raise ValueError("La licencia contiene un estado no válido.")

        is_perpetual = payload.get("perpetual") is True
        if is_perpetual:
            if payload["vigencia_hasta"] is not None:
                raise ValueError(
                    "Una licencia perpetua no puede tener fecha de vencimiento."
                )
            expiry = None
        else:
            try:
                expiry = date.fromisoformat(payload["vigencia_hasta"])
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    "La vigencia de la licencia debe tener formato AAAA-MM-DD."
                ) from exc

        if expected_installation_id and (
            payload["installation_id"] != expected_installation_id
        ):
            raise ValueError(
                "La licencia fue emitida para otra instalación."
            )

        public_key = LicenseServiceV2._load_public_key()
        from cryptography.exceptions import InvalidSignature

        try:
            signature = base64.b64decode(
                signature_value,
                validate=True,
            )
            public_key.verify(
                signature,
                LicenseServiceV2.canonical_payload(payload),
            )
        except InvalidSignature as exc:
            raise ValueError("La firma digital de la licencia no es válida.") from exc
        except (ValueError, TypeError, OSError) as exc:
            raise ValueError("La firma digital de la licencia no es válida.") from exc

        return payload, signature_value, expiry

    @staticmethod
    def apply_license_file(file_path):
        path = Path(file_path)
        if path.suffix.lower() != ".fusionalic":
            raise ValueError("El archivo debe tener extensión .fusionalic.")

        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"No se pudo leer el archivo de licencia: {exc}") from exc

        installation_id = InstallationService.get_installation_id()
        payload, signature, expiry = LicenseServiceV2.verify_license_document(
            document,
            expected_installation_id=installation_id,
        )
        signed_payload = json.dumps(
            document,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        LicenseRepository.apply_signed_license(
            payload,
            signed_payload,
            signature,
        )
        return LicenseServiceV2._snapshot(payload, expiry)

    @staticmethod
    def get_current_license():
        installation_id = InstallationService.get_installation_id()
        record = LicenseRepository.get_by_installation(installation_id)
        if not record:
            return None

        try:
            document = json.loads(record.get("signed_payload") or "")
            payload, _, expiry = LicenseServiceV2.verify_license_document(
                document,
                expected_installation_id=installation_id,
            )
            return LicenseServiceV2._snapshot(payload, expiry)
        except (
            ValueError,
            TypeError,
            json.JSONDecodeError,
            FileNotFoundError,
            RuntimeError,
        ) as exc:
            return {
                "plan": "GRATUITO",
                "estado": "VENCIDA",
                "vigencia_hasta": record.get("vigencia_hasta"),
                "dias_restantes": 0,
                "error": str(exc),
                "capabilities": LicensingService.get_capabilities("GRATUITO"),
            }

    @staticmethod
    def _snapshot(payload, expiry):
        forced_state = payload.get("estado")
        if expiry is None:
            remaining_days = None
            state = (
                forced_state
                if forced_state in {"VENCIDA", "SUSPENDIDA", "TRANSFERIDA"}
                else "ACTIVA"
            )
        else:
            today = date.today()
            remaining_days = (expiry - today).days
            if forced_state in {"VENCIDA", "SUSPENDIDA", "TRANSFERIDA"}:
                state = forced_state
            elif remaining_days < 0:
                state = "VENCIDA"
            elif remaining_days <= LicensingService.PRE_WARNING_DAYS:
                state = "PREAVISO"
            else:
                state = "ACTIVA"

        return {
            "license_id": payload["license_id"],
            "installation_id": payload["installation_id"],
            "plan": payload["plan"],
            "estado": state,
            "vigencia_hasta": expiry.isoformat() if expiry else None,
            "dias_restantes": (
                max(remaining_days, 0)
                if remaining_days is not None
                else None
            ),
            "capabilities": LicensingService.get_capabilities(payload["plan"]),
        }

    @staticmethod
    def apply_to_user(user):
        if not user:
            return user

        license_snapshot = LicenseServiceV2.get_current_license()
        if license_snapshot is None:
            return user

        user["plan"] = license_snapshot["plan"]
        user["licencia"] = license_snapshot
        return user
