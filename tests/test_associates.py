import os
import tempfile
import unittest
import uuid
from pathlib import Path

_test_directory = tempfile.TemporaryDirectory(prefix="opria-associate-tests-")
os.environ["DATABASE_PATH"] = str(Path(_test_directory.name) / "test.db")

from database.connection import database_connection, initialize_database
from database_operations.associates import (
    create_associate,
    get_associate_context,
    list_associate_opportunities,
    list_associate_resources,
    list_associates,
)
from database_operations.mvp import approve_user

PASSWORD = "CorrectHorseBattery9"


class AssociateTests(unittest.TestCase):
    def setUp(self):
        db_path = Path(os.environ["DATABASE_PATH"])
        if db_path.exists():
            db_path.unlink()
        initialize_database()
        self.admin = self._user("admin@example.test", admin=True)
        self.manager = self._user("manager@example.test")
        self.plain = self._user("plain@example.test")
        self.org = self._organization("Institución A", self.manager, "owner")
        self.other_org = self._organization("Institución B", self.plain, "member")

    def _user(self, email, admin=False):
        user_id = str(uuid.uuid4())
        with database_connection() as connection:
            connection.execute(
                "INSERT INTO users (id,email,password_hash,full_name,status) "
                "VALUES (?,?, 'x', ?, 'active')",
                (user_id, email, email.split("@")[0]),
            )
            if admin:
                connection.execute(
                    "INSERT INTO user_admin_roles (id,user_id,role) VALUES (?,?,'superadmin')",
                    (str(uuid.uuid4()), user_id),
                )
        return user_id

    def _organization(self, name, user_id, role):
        org_id = str(uuid.uuid4())
        with database_connection() as connection:
            connection.execute(
                "INSERT INTO organizations (id,name,organization_type,status) "
                "VALUES (?,?, 'institution','active')",
                (org_id, name),
            )
            connection.execute(
                "INSERT INTO organization_members (id,organization_id,user_id,"
                "organization_role,status) VALUES (?,?,?,?,'active')",
                (str(uuid.uuid4()), org_id, user_id, role),
            )
        return org_id

    def _project(self, title, owner_user=None, owner_org=None, visibility="public"):
        with database_connection() as connection:
            connection.execute(
                "INSERT INTO projects (id,title,description,project_type,owner_user_id,"
                "owner_organization_id,visibility,status) "
                "VALUES (?,?, 'd','business_need',?,?,?,'published')",
                (str(uuid.uuid4()), title, owner_user, owner_org, visibility),
            )

    def test_only_institution_managers_can_create_associates(self):
        with self.assertRaises(PermissionError):
            create_associate(self.plain, self.org, "Ana", "ana@example.test", PASSWORD, PASSWORD)

    def test_associate_needs_opria_approval_and_sees_scoped_content(self):
        associate_id = create_associate(
            self.manager, self.org, "Ana Pérez", "ana@example.test", PASSWORD, PASSWORD
        )
        with database_connection() as connection:
            self.assertEqual(
                connection.execute("SELECT status FROM users WHERE id=?", (associate_id,))
                .fetchone()["status"], "pending",
            )
        with self.assertRaises(PermissionError):
            list_associate_opportunities(associate_id)

        approve_user(self.admin, associate_id, True)
        self.assertEqual(get_associate_context(associate_id)["id"], self.org)

        self._project("Propia", owner_org=self.org)
        self._project("De OPRIA", owner_user=self.admin)
        self._project("Ajena", owner_org=self.other_org)
        self._project("Privada", owner_org=self.org, visibility="private")
        titles = {item["title"] for item in list_associate_opportunities(associate_id)}
        self.assertEqual(titles, {"Propia", "De OPRIA"})
        self.assertEqual(list_associate_resources(associate_id), [])
        self.assertEqual(len(list_associates(self.manager, self.org)), 1)

    def test_duplicate_email_is_rejected(self):
        with self.assertRaises(ValueError):
            create_associate(
                self.manager, self.org, "Dup", "plain@example.test", PASSWORD, PASSWORD
            )


if __name__ == "__main__":
    unittest.main()
