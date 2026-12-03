import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

import database.connection as db
from database_operations.showcase import list_admin_offers, list_public_offers, save_offer
from modules.dashboard.registry import get_visible_modules


class ShowcaseTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        patcher = patch.object(db, "DATABASE_PATH", str(Path(self.directory.name) / "test.db"))
        patcher.start()
        self.addCleanup(patcher.stop)
        db.initialize_database()
        with db.database_connection() as connection:
            connection.executemany(
                """INSERT INTO users (id, email, password_hash, full_name, status)
                   VALUES (?, ?, 'hash', ?, ?)""",
                [
                    ("admin", "admin@example.test", "Admin", "active"),
                    ("member", "member@example.test", "Member", "active"),
                    ("inactive", "inactive@example.test", "Inactive", "suspended"),
                ],
            )
            connection.executemany(
                "INSERT INTO user_admin_roles (id, user_id, role) VALUES (?, ?, 'superadmin')",
                [("a1", "admin"), ("a2", "inactive")],
            )
        self.offer = {
            "title": "Webinar", "description": "Conoce la red",
            "category": "webinar", "provider": "OPRIA",
            "pricing": "free", "access_url": "https://example.test/event",
            "instructions": "", "status": "draft",
        }

    def test_create_publish_edit_and_return_to_draft(self):
        offer_id = save_offer("admin", self.offer)
        self.assertEqual(list_public_offers(), [])
        self.assertEqual(list_admin_offers("admin")[0]["status"], "draft")

        updated = dict(self.offer, status="published", pricing="paid",
                       price="24,50", currency="eur")
        save_offer("admin", updated, offer_id)
        item = list_public_offers()[0]
        self.assertEqual((item["id"], item["price_cents"], item["currency"]),
                         (offer_id, 2450, "EUR"))
        self.assertNotIn("created_by", item)

        save_offer("admin", dict(updated, status="draft"), offer_id)
        self.assertEqual(list_public_offers(), [])
        with db.database_connection() as connection:
            self.assertEqual(connection.execute(
                "SELECT COUNT(*) FROM audit_logs WHERE entity_id=?", (offer_id,)
            ).fetchone()[0], 3)
        db.initialize_database()
        self.assertEqual(list_admin_offers("admin")[0]["status"], "draft")

    def test_only_active_admins_can_create_read_drafts_or_edit(self):
        offer_id = save_offer("admin", self.offer)
        for actor in ("member", "inactive", None):
            with self.subTest(actor=actor):
                with self.assertRaises(PermissionError):
                    save_offer(actor, self.offer)
                with self.assertRaises(PermissionError):
                    save_offer(actor, self.offer, offer_id)
                with self.assertRaises(PermissionError):
                    list_admin_offers(actor)
        self.assertEqual(list_admin_offers("admin")[0]["title"], "Webinar")

    def test_invalid_offers_do_not_get_saved(self):
        invalid = [
            {"title": ""}, {"category": "invalid"}, {"status": "invalid"},
            {"access_url": "", "instructions": ""},
            {"access_url": "javascript:alert(1)"}, {"access_url": "https://example.test:bad"},
            {"pricing": "paid", "price": "0", "currency": "USD"},
            {"pricing": "paid", "price": "1.999", "currency": "USD"},
            {"pricing": "paid", "price": "1", "currency": "U$D"},
        ]
        for fields in invalid:
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                save_offer("admin", dict(self.offer, **fields))
        self.assertEqual(list_admin_offers("admin"), [])

    def test_admin_form_and_public_catalog(self):
        admin = AppTest.from_string(
            "from modules.admin.showcase import render_admin_showcase\n"
            "render_admin_showcase({'id': 'admin'})"
        ).run()
        self.assertFalse(admin.exception)
        admin.text_input[0].set_value("Webinar público")
        admin.text_area[0].set_value("Contenido de ejemplo")
        admin.text_area[1].set_value("Contacta con OPRIA")
        admin.selectbox[2].set_value("published")
        admin.button[0].click().run()
        self.assertFalse(admin.exception)
        self.assertEqual(list_public_offers()[0]["title"], "Webinar público")
        self.assertEqual(list_admin_offers("admin")[0]["status"], "published")

        other_offer = dict(self.offer, title="Otro proyecto", status="published")
        other_offer_id = save_offer("admin", other_offer)
        public = AppTest.from_string(
            "from modules.components.showcase import render_showcase\nrender_showcase()"
        ).run()
        self.assertFalse(public.exception)
        self.assertEqual(
            {item.label for item in public.expander},
            {"Webinar público", "Otro proyecto"},
        )

        admin.selectbox[5].set_value("draft")
        admin.button[1].click().run()
        self.assertFalse(admin.exception)
        save_offer("admin", dict(other_offer, status="draft"), other_offer_id)
        self.assertEqual(list_public_offers(), [])
        self.assertEqual(list_admin_offers("admin")[0]["status"], "draft")
        public.run()
        self.assertTrue(any("Aún no hay ofertas" in item.value for item in public.info))
        self.assertFalse(any("Webinar público" in item.value for item in public.markdown))

    def test_dashboard_module_is_visible(self):
        self.assertIn("showcase", [module.key for module in get_visible_modules({})])


if __name__ == "__main__":
    unittest.main()
