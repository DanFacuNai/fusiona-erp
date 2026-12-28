import base64
import gc
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
)

from app import database
from app.repositories.license_repository import LicenseRepository
from app.services.installation_service import InstallationService
from app.services.license_service_v2 import LicenseServiceV2
from app.services.licensing_service import LicensingService
from app.services.user_service import UserService
from app.repositories.user_repository import UserRepository
from license_manager.app import database as manager_database


class LicensingV2Tests(unittest.TestCase):
    def setUp(self):
        fd, db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.db_path = Path(db_path)
        self.old_db_path = database.DB_PATH
        database.DB_PATH = self.db_path
        database.initialize_database()

        self.key_dir = Path(tempfile.mkdtemp())
        self.private_key = Ed25519PrivateKey.generate()
        public_key_path = self.key_dir / "license_public_key.pem"
        public_key_path.write_bytes(
            self.private_key.public_key().public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo,
            )
        )
        self.public_key_env = os.environ.get(
            LicenseServiceV2.PUBLIC_KEY_ENV
        )
        os.environ[LicenseServiceV2.PUBLIC_KEY_ENV] = str(public_key_path)

    def tearDown(self):
        database.DB_PATH = self.old_db_path
        if self.public_key_env is None:
            os.environ.pop(LicenseServiceV2.PUBLIC_KEY_ENV, None)
        else:
            os.environ[LicenseServiceV2.PUBLIC_KEY_ENV] = self.public_key_env
        for path in self.key_dir.iterdir():
            path.unlink()
        self.key_dir.rmdir()
        gc.collect()
        if self.db_path.exists():
            try:
                self.db_path.unlink()
            except PermissionError:
                pass

    def signed_document(self, **overrides):
        payload = {
            "license_id": "LIC-2027-000001",
            "installation_id": InstallationService.get_installation_id(),
            "plan": "NEGOCIO",
            "vigencia_hasta": "2027-12-31",
        }
        payload.update(overrides)
        signature = self.private_key.sign(
            LicenseServiceV2.canonical_payload(payload)
        )
        return {
            **payload,
            "signature": base64.b64encode(signature).decode("ascii"),
        }

    def test_installation_id_is_stable_and_has_expected_format(self):
        installation_id = InstallationService.get_installation_id()
        self.assertRegex(installation_id, r"^FUSIONA-AR-[A-F0-9]{8}$")
        self.assertEqual(
            installation_id,
            InstallationService.get_installation_id(),
        )

    def test_signed_license_is_verified_for_its_installation(self):
        document = self.signed_document()
        payload, _, _ = LicenseServiceV2.verify_license_document(
            document,
            expected_installation_id=InstallationService.get_installation_id(),
        )
        self.assertEqual(payload["plan"], "NEGOCIO")

    def test_signed_perpetual_license_is_active_without_expiry(self):
        document = self.signed_document(
            license_id="LIC-2027-PERPETUAL",
            plan="INTEGRAL",
            perpetual=True,
            vigencia_hasta=None,
        )
        payload, _, expiry = LicenseServiceV2.verify_license_document(
            document,
            expected_installation_id=InstallationService.get_installation_id(),
        )
        snapshot = LicenseServiceV2._snapshot(payload, expiry)

        self.assertIsNone(expiry)
        self.assertEqual(snapshot["plan"], "INTEGRAL")
        self.assertEqual(snapshot["estado"], "ACTIVA")
        self.assertIsNone(snapshot["vigencia_hasta"])
        self.assertIsNone(snapshot["dias_restantes"])

    def test_perpetual_license_rejects_non_null_expiry(self):
        document = self.signed_document(
            perpetual=True,
            vigencia_hasta="2099-12-31",
        )
        with self.assertRaisesRegex(ValueError, "no puede tener fecha"):
            LicenseServiceV2.verify_license_document(document)

    def test_signed_license_rejects_tampering_and_other_installation(self):
        document = self.signed_document()
        document["plan"] = "INTEGRAL"
        with self.assertRaisesRegex(ValueError, "firma digital"):
            LicenseServiceV2.verify_license_document(document)

        document = self.signed_document()
        with self.assertRaisesRegex(ValueError, "otra instalación"):
            LicenseServiceV2.verify_license_document(
                document,
                expected_installation_id="FUSIONA-AR-00000000",
            )

    def test_license_file_import_persists_verified_signed_record(self):
        document = self.signed_document()
        license_path = self.key_dir / "license.fusionalic"
        license_path.write_text(
            json.dumps(document),
            encoding="utf-8",
        )

        result = LicenseServiceV2.apply_license_file(license_path)
        stored = LicenseRepository.get_by_installation(
            InstallationService.get_installation_id()
        )
        self.assertEqual(result["plan"], "NEGOCIO")
        self.assertEqual(stored["license_id"], document["license_id"])
        self.assertTrue(stored["signed_payload"])
        self.assertTrue(stored["firma"])

    def test_perpetual_license_file_import_persists_with_legacy_db_sentinel(self):
        document = self.signed_document(
            license_id="LIC-2027-PERPETUAL",
            plan="INTEGRAL",
            perpetual=True,
            vigencia_hasta=None,
        )
        license_path = self.key_dir / "perpetual.fusionalic"
        license_path.write_text(
            json.dumps(document),
            encoding="utf-8",
        )

        result = LicenseServiceV2.apply_license_file(license_path)
        stored = LicenseRepository.get_by_installation(
            InstallationService.get_installation_id()
        )

        self.assertEqual(result["estado"], "ACTIVA")
        self.assertIsNone(result["vigencia_hasta"])
        self.assertEqual(stored["vigencia_hasta"], "")
        stored_document = json.loads(stored["signed_payload"])
        self.assertTrue(stored_document["perpetual"])

    def test_dual_read_keeps_legacy_data_when_no_v2_license_exists(self):
        user = {
            "plan": "NEGOCIO",
            "licencia": {"plan": "NEGOCIO", "estado": "ACTIVA"},
        }
        with patch.object(LicenseServiceV2, "get_current_license", return_value=None):
            self.assertIs(LicenseServiceV2.apply_to_user(user), user)

        new_license = {
            "plan": "INTEGRAL",
            "estado": "ACTIVA",
            "vigencia_hasta": "2027-12-31",
            "dias_restantes": 400,
        }
        with patch.object(
            LicenseServiceV2,
            "get_current_license",
            return_value=new_license,
        ):
            updated = LicenseServiceV2.apply_to_user(user)
        self.assertEqual(updated["plan"], "INTEGRAL")
        self.assertEqual(updated["licencia"], new_license)

    def test_authentication_prefers_new_license_and_falls_back_to_legacy(self):
        user = {
            "id": 7,
            "plan": "NEGOCIO",
            "licencia": {"plan": "NEGOCIO", "estado": "ACTIVA"},
        }
        with patch.object(UserRepository, "authenticate", return_value=user):
            with patch.object(
                LicenseServiceV2,
                "get_current_license",
                return_value=None,
            ):
                self.assertIs(UserService.authenticate("user", "password"), user)

            new_license = {
                "plan": "INTEGRAL",
                "estado": "ACTIVA",
                "vigencia_hasta": "2027-12-31",
                "dias_restantes": 400,
            }
            with patch.object(
                LicenseServiceV2,
                "get_current_license",
                return_value=new_license,
            ):
                resolved = UserService.authenticate("user", "password")

        self.assertEqual(resolved["plan"], "INTEGRAL")
        self.assertEqual(resolved["licencia"], new_license)

    def test_legacy_license_status_does_not_extend_expired_access(self):
        snapshot = LicensingService.build_license_snapshot(
            "NEGOCIO",
            "2000-01-01 00:00:00",
            "ACTIVA",
        )
        self.assertEqual(snapshot["estado"], "VENCIDA")
        self.assertFalse(
            LicensingService.user_has_capability(
                {"plan": "NEGOCIO", "licencia": snapshot},
                "reportes",
            )
        )

    def test_free_plan_explains_how_to_enable_manufacturing(self):
        user = {
            "plan": "GRATUITO",
            "licencia": {"plan": "GRATUITO", "estado": "ACTIVA"},
        }
        self.assertFalse(
            LicensingService.user_has_capability(user, "produccion")
        )
        self.assertEqual(
            LicensingService.get_minimum_plan_for_capability("produccion"),
            "INTEGRAL",
        )
        message = LicensingService.get_upgrade_message(user, "produccion")
        self.assertIn("no está incluido", message)
        self.assertIn("INTEGRAL", message)
        self.assertIn("Administración FUSIONA", message)

    def test_erp_has_no_legacy_license_issuance_entry_points(self):
        self.assertFalse(hasattr(LicensingService, "issue_license"))
        self.assertFalse(hasattr(UserService, "save_license_state"))

    def test_license_manager_uses_separate_database_with_required_tables(self):
        fd, manager_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        original_path = manager_database.DB_PATH
        try:
            manager_database.DB_PATH = Path(manager_path)
            manager_database.initialize_database()
            with manager_database.get_connection() as conn:
                tables = {
                    row["name"]
                    for row in conn.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    ).fetchall()
                }
            self.assertTrue(
                {
                    "clientes_licencia",
                    "instalaciones",
                    "licencias",
                    "licencias_historial",
                }.issubset(tables)
            )
            self.assertNotEqual(manager_database.DB_PATH, database.DB_PATH)
        finally:
            manager_database.DB_PATH = original_path
            gc.collect()
            try:
                Path(manager_path).unlink(missing_ok=True)
            except PermissionError:
                pass


if __name__ == "__main__":
    unittest.main()
