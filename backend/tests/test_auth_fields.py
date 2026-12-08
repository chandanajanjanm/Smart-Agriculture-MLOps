import tempfile
import unittest
from http.cookies import SimpleCookie
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException, Response

from backend.app import database
from backend.app.api.routes import auth, fields


class AccountAndFieldTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database_path_patch = patch.object(
            database, "DATABASE_PATH", Path(self.temporary_directory.name) / "test.sqlite3"
        )
        self.initialized_patch = patch.object(database, "_initialized", False)
        self.database_path_patch.start()
        self.initialized_patch.start()

    def tearDown(self) -> None:
        self.initialized_patch.stop()
        self.database_path_patch.stop()
        self.temporary_directory.cleanup()

    def register_user(self, email: str, response: Response) -> dict:
        request = auth.RegisterRequest(
            full_name="Avery Farmer",
            farm_name="Cedar Ridge",
            email=email,
            password="secure-passphrase",
        )
        return auth.register(request, response)

    def test_registration_hashes_password_and_returns_http_only_session(self) -> None:
        response = Response()
        user = self.register_user(" Avery@example.com ", response)
        cookie = SimpleCookie(response.headers["set-cookie"])[auth.SESSION_COOKIE]

        self.assertEqual(user["email"], "avery@example.com")
        self.assertTrue(cookie["httponly"])
        self.assertEqual(auth.require_user(cookie.value)["id"], user["id"])
        with database.database_connection() as connection:
            stored_hash = connection.execute(
                "SELECT password_hash FROM users WHERE id = ?", (user["id"],)
            ).fetchone()["password_hash"]
        self.assertNotEqual(stored_hash, "secure-passphrase")
        self.assertTrue(auth._verify_password("secure-passphrase", stored_hash))
        self.assertFalse(auth._verify_password("incorrect", stored_hash))

        login_response = Response()
        signed_in = auth.login(
            auth.LoginRequest(email="AVERY@example.com", password="secure-passphrase"),
            login_response,
        )
        login_cookie = SimpleCookie(login_response.headers["set-cookie"])[auth.SESSION_COOKIE]
        self.assertEqual(signed_in["id"], user["id"])
        self.assertEqual(auth.require_user(login_cookie.value)["email"], "avery@example.com")
        with self.assertRaises(HTTPException) as raised:
            auth.login(
                auth.LoginRequest(email="avery@example.com", password="wrong-password"),
                Response(),
            )
        self.assertEqual(raised.exception.status_code, 401)

    def test_field_estimate_persists_to_owning_account_and_can_be_removed(self) -> None:
        first_response = Response()
        first_user = self.register_user("avery@example.com", first_response)
        second_user = self.register_user("sam@example.com", Response())
        session_cookie = SimpleCookie(first_response.headers["set-cookie"])[auth.SESSION_COOKIE]
        authenticated_user = auth.require_user(session_cookie.value)
        request = fields.FieldCreate(
            name="East pasture",
            crop="Wheat",
            area_hectares=2.5,
            planting_date="2026-06-08",
            soil_type="Loamy",
            fertilizer_used="Urea",
            irrigation_type="Rainfed",
        )

        with patch("backend.app.api.routes.fields.estimate_yield", return_value=3.2):
            created = fields.create_field(request, authenticated_user)

        self.assertEqual(created["yield_t_per_ha"], 3.2)
        self.assertEqual(created["estimated_production_tonnes"], 8.0)
        self.assertEqual(len(fields.list_fields(authenticated_user)), 1)
        self.assertEqual(fields.list_fields(second_user), [])

        fields.delete_field(created["id"], Response(), authenticated_user)
        self.assertEqual(fields.list_fields(authenticated_user), [])

    def test_duplicate_email_is_rejected(self) -> None:
        self.register_user("avery@example.com", Response())

        with self.assertRaises(HTTPException) as raised:
            self.register_user("AVERY@example.com", Response())

        self.assertEqual(raised.exception.status_code, 409)

    def test_invalid_field_owner_cannot_delete_another_accounts_field(self) -> None:
        first_user = self.register_user("avery@example.com", Response())
        second_user = self.register_user("sam@example.com", Response())
        request = fields.FieldCreate(
            name="North field",
            crop="Rice",
            area_hectares=1.0,
            planting_date="2026-06-08",
            soil_type="Clay",
            fertilizer_used="DAP",
            irrigation_type="Drip Irrigation",
        )
        with patch("backend.app.api.routes.fields.estimate_yield", return_value=2.1):
            created = fields.create_field(request, first_user)

        with self.assertRaises(HTTPException) as raised:
            fields.delete_field(created["id"], Response(), second_user)

        self.assertEqual(raised.exception.status_code, 404)
        self.assertEqual(len(fields.list_fields(first_user)), 1)


if __name__ == "__main__":
    unittest.main()
