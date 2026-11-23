import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

import database.connection as db
from database.seed import create_initial_superadmin
from modules.auth.login import authenticate_user


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        db_patch = patch.object(db, "DATABASE_PATH", Path(self.directory.name) / "test.db")
        db_patch.start()
        self.addCleanup(db_patch.stop)
        env_patch = patch.dict(os.environ, {
            "BOOTSTRAP_ADMIN_EMAIL": "",
            "BOOTSTRAP_ADMIN_PASSWORD": "",
            "BOOTSTRAP_ADMIN_NAME": "Environment Admin",
        })
        env_patch.start()
        self.addCleanup(env_patch.stop)

    def test_streamlit_secrets_bootstrap_login_and_rerun(self):
        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "main.py"))
        app.secrets["BOOTSTRAP_ADMIN_EMAIL"] = "admin@example.test"
        app.secrets["BOOTSTRAP_ADMIN_PASSWORD"] = "test-password-123"
        app.secrets["BOOTSTRAP_ADMIN_NAME"] = "Test Administrator"
        app.run(timeout=30)
        self.assertFalse(app.exception)

        success, user, error = authenticate_user("admin@example.test", "test-password-123")
        self.assertTrue(success, error)
        self.assertEqual(user["full_name"], "Test Administrator")
        self.assertEqual(user["status"], "active")

        app.run(timeout=30)
        self.assertFalse(app.exception)
        with db.database_connection() as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM users").fetchone()[0], 1)
            self.assertEqual(connection.execute(
                "SELECT role FROM user_admin_roles WHERE user_id = ?", (user["id"],)
            ).fetchone()["role"], "superadmin")

    def test_language_buttons_work_across_public_views_and_admin(self):
        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "main.py"))
        app.secrets["BOOTSTRAP_ADMIN_EMAIL"] = "admin@example.test"
        app.secrets["BOOTSTRAP_ADMIN_PASSWORD"] = "test-password-123"
        app.run(timeout=30)
        self.assertFalse(app.exception)
        self.assertIn("Únete", [button.label for button in app.button])

        app.button(key="public_language_en").click().run(timeout=30)
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["language"], "en")
        self.assertIn("Join us", [button.label for button in app.button])
        self.assertIn("#### What you can do on the platform", [item.value for item in app.markdown])

        next(button for button in app.button if button.label == "Log in").click().run(timeout=30)
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["language"], "en")
        self.assertIn("Email address", [field.label for field in app.text_input])
        app.text_input(key="login_email").input("admin@example.test")
        app.text_input(key="login_password").input("test-password-123")
        next(button for button in app.button if button.label == "Sign in").click().run(timeout=30)
        self.assertFalse(app.exception)
        self.assertIn("Log out", [button.label for button in app.button])
        app.button(key="sidebar_language_es").click().run(timeout=30)
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["language"], "es")
        self.assertIn("Cerrar sesión", [button.label for button in app.button])

    def test_registration_language_and_member_dashboard(self):
        from modules.auth.register import register_user

        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "main.py"))
        app.run(timeout=30)
        next(button for button in app.button if button.label == "Únete").click().run(timeout=30)
        self.assertIn("Nombre completo", [field.label for field in app.text_input])
        app.button(key="public_language_en").click().run(timeout=30)
        self.assertFalse(app.exception)
        self.assertIn("Full name", [field.label for field in app.text_input])
        self.assertIn("Registration type", [field.label for field in app.radio])

        success, message = register_user(
            "Test Member", "member@example.test", "test-password-123",
            "test-password-123", "individual",
        )
        self.assertTrue(success, message)
        with db.database_connection() as connection:
            connection.execute("UPDATE users SET status = 'active' WHERE email = ?", ("member@example.test",))
        next(button for button in app.button if button.label == "Log in").click().run(timeout=30)
        app.text_input(key="login_email").input("member@example.test")
        app.text_input(key="login_password").input("test-password-123")
        next(button for button in app.button if button.label == "Sign in").click().run(timeout=30)
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["language"], "en")
        self.assertIn("Log out", [button.label for button in app.button])
        self.assertTrue(any("Hello, Test" in item.value for item in app.markdown))

    def test_environment_fallback_and_existing_password_is_preserved(self):
        db.initialize_database()
        with patch.dict(os.environ, {
            "BOOTSTRAP_ADMIN_EMAIL": "admin@example.test",
            "BOOTSTRAP_ADMIN_PASSWORD": "original-password-123",
        }):
            create_initial_superadmin()
        create_initial_superadmin({
            "BOOTSTRAP_ADMIN_EMAIL": "admin@example.test",
            "BOOTSTRAP_ADMIN_PASSWORD": "different-password-123",
        })
        self.assertTrue(authenticate_user("admin@example.test", "original-password-123")[0])
        self.assertFalse(authenticate_user("admin@example.test", "different-password-123")[0])

    def test_existing_user_is_not_promoted(self):
        db.initialize_database()
        with db.database_connection() as connection:
            connection.execute(
                "INSERT INTO users (id, email, password_hash, full_name, status) "
                "VALUES ('member', 'admin@example.test', 'hash', 'Member', 'active')"
            )
        with self.assertRaises(RuntimeError):
            create_initial_superadmin({
                "BOOTSTRAP_ADMIN_EMAIL": "admin@example.test",
                "BOOTSTRAP_ADMIN_PASSWORD": "test-password-123",
            })
        with db.database_connection() as connection:
            self.assertEqual(connection.execute(
                "SELECT COUNT(*) FROM user_admin_roles"
            ).fetchone()[0], 0)

    def test_missing_and_incomplete_credentials(self):
        db.initialize_database()
        self.assertIn("not configured", create_initial_superadmin())
        with self.assertRaises(ValueError):
            create_initial_superadmin({"BOOTSTRAP_ADMIN_EMAIL": "admin@example.test"})


if __name__ == "__main__":
    unittest.main()
