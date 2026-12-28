import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.services.license_service_v2 import LicenseServiceV2
from license_manager.issue_license import main as license_manager_main
from license_manager.issuer import (
    build_license_document,
    generate_signing_key,
    write_license_file,
)
from prepare_release import find_unexpected_key_material


class LicenseIssuerTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        self.private_path = self.root / "private.pem"
        self.public_path = self.root / "public.pem"
        self.passphrase = b"test-signing-passphrase"
        generate_signing_key(
            self.private_path,
            self.public_path,
            self.passphrase,
        )

    def tearDown(self):
        self.directory.cleanup()

    def test_issues_perpetual_license_verified_by_beta_verifier(self):
        document = build_license_document(
            self.private_path,
            self.passphrase,
            "FUSIONA-AR-A090C97E",
            "INTEGRAL",
            public_key_path=self.public_path,
            perpetual=True,
            license_id="LIC-TEST-PERPETUAL",
        )

        with patch.dict(
            os.environ,
            {LicenseServiceV2.PUBLIC_KEY_ENV: str(self.public_path)}
        ):
            payload, _, expiry = LicenseServiceV2.verify_license_document(
                document,
                expected_installation_id="FUSIONA-AR-A090C97E",
            )
        snapshot = LicenseServiceV2._snapshot(payload, expiry)

        self.assertIsNone(expiry)
        self.assertTrue(payload["perpetual"])
        self.assertEqual(snapshot["plan"], "INTEGRAL")
        self.assertEqual(snapshot["estado"], "ACTIVA")
        self.assertIsNone(snapshot["dias_restantes"])

    def test_issues_expiring_license_in_existing_beta_format(self):
        document = build_license_document(
            self.private_path,
            self.passphrase,
            "FUSIONA-AR-A090C97E",
            "INTEGRAL",
            public_key_path=self.public_path,
            expires="2099-12-31",
        )

        self.assertNotIn("perpetual", document)
        self.assertEqual(document["vigencia_hasta"], "2099-12-31")
        with patch.dict(
            os.environ,
            {LicenseServiceV2.PUBLIC_KEY_ENV: str(self.public_path)}
        ):
            payload, _, expiry = LicenseServiceV2.verify_license_document(
                document
            )
        self.assertEqual(payload["plan"], "INTEGRAL")
        self.assertEqual(expiry.isoformat(), "2099-12-31")

    def test_refuses_to_sign_for_public_key_not_in_beta(self):
        other_public_path = self.root / "other-public.pem"
        other_private_path = self.root / "other-private.pem"
        generate_signing_key(
            other_private_path,
            other_public_path,
            self.passphrase,
        )
        with self.assertRaisesRegex(ValueError, "no corresponde"):
            build_license_document(
                self.private_path,
                self.passphrase,
                "FUSIONA-AR-A090C97E",
                "INTEGRAL",
                public_key_path=other_public_path,
                perpetual=True,
            )

    def test_private_key_cannot_be_created_inside_project(self):
        inside_repo = Path(__file__).resolve().parents[1] / "private.pem"
        with self.assertRaisesRegex(ValueError, "fuera de la carpeta"):
            generate_signing_key(
                inside_repo,
                self.root / "unused-public.pem",
                self.passphrase,
            )
        self.assertFalse(inside_repo.exists())

    def test_release_key_scan_allows_only_the_beta_public_key(self):
        app_dir = self.root / "app"
        keys_dir = app_dir / "keys"
        keys_dir.mkdir(parents=True)
        public_key = keys_dir / "license_public_key.pem"
        public_key.write_text("public key", encoding="ascii")

        self.assertEqual(find_unexpected_key_material(app_dir), [])

        private_key = keys_dir / "license_private_key.pem"
        private_key.write_text("private key", encoding="ascii")
        self.assertEqual(
            find_unexpected_key_material(app_dir),
            [private_key],
        )

    def test_license_output_is_not_overwritten(self):
        output = self.root / "license.fusionalic"
        write_license_file({"license_id": "first"}, output)
        with self.assertRaises(FileExistsError):
            write_license_file({"license_id": "second"}, output)

    def test_cli_provisions_key_and_issues_applicable_license(self):
        private_path = self.root / "cli-private.pem"
        public_path = self.root / "cli-public.pem"
        license_path = self.root / "cli-license.fusionalic"
        output = io.StringIO()

        with patch(
            "license_manager.issue_license._read_passphrase",
            return_value=self.passphrase,
        ), contextlib.redirect_stdout(output):
            self.assertEqual(
                license_manager_main([
                    "init-key",
                    "--private-key",
                    str(private_path),
                    "--public-key",
                    str(public_path),
                ]),
                0,
            )

        with patch(
            "license_manager.issue_license._read_passphrase",
            return_value=self.passphrase,
        ), contextlib.redirect_stdout(output):
            self.assertEqual(
                license_manager_main([
                    "issue",
                    "--installation-id",
                    "FUSIONA-AR-A090C97E",
                    "--plan",
                    "INTEGRAL",
                    "--perpetual",
                    "--output",
                    str(license_path),
                    "--private-key",
                    str(private_path),
                    "--public-key",
                    str(public_path),
                ]),
                0,
            )

        with patch.dict(
            os.environ,
            {LicenseServiceV2.PUBLIC_KEY_ENV: str(public_path)}
        ):
            payload, _, expiry = LicenseServiceV2.verify_license_document(
                json.loads(license_path.read_text(encoding="utf-8")),
                expected_installation_id="FUSIONA-AR-A090C97E",
            )
        self.assertEqual(payload["plan"], "INTEGRAL")
        self.assertIsNone(expiry)


if __name__ == "__main__":
    unittest.main()
