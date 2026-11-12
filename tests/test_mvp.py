import os
import tempfile
import unittest
import uuid
from pathlib import Path

_test_directory = tempfile.TemporaryDirectory(prefix="opria-mvp-tests-")
os.environ["DATABASE_PATH"] = str(Path(_test_directory.name) / "test.db")

from database.connection import database_connection, initialize_database
from database_operations.mvp import (
    approve_user,
    add_organization_member,
    delete_user,
    create_connection_request,
    list_connection_requests,
    list_directory,
    list_organization_members,
    list_organizations,
    list_events,
    list_moderation_queue,
    list_opportunities,
    moderate_item,
    register_for_event,
    respond_connection,
    get_publishing_status,
    set_publish_permission,
    set_user_plan,
    save_organization,
    set_organization_status,
    submit_event,
    submit_opportunity,
)
from database_operations.challenges import (
    close_challenge,
    confirm_selection_as_challenger,
    confirm_selection_as_opria,
    list_challenges,
    list_presented_proposals,
    shortlist_proposal,
    submit_challenge,
    submit_proposal,
)
from modules.auth.register import register_user
from database_operations.opria_projects import (
    confirm_completion_as_opria,
    confirm_completion_as_requester,
    list_my_opria_projects,
    list_opria_projects_for_admin,
    set_opria_project_status,
    submit_opria_project,
)
from database_operations.notifications import (
    build_whatsapp_url,
    list_unread_notifications,
    mark_notification_read,
    request_access,
)


class MvpWorkflowTests(unittest.TestCase):
    def setUp(self):
        db_path = Path(os.environ["DATABASE_PATH"])
        if db_path.exists():
            db_path.unlink()
        initialize_database()
        self.admin = self._create_user("admin@example.test", "active", "base", admin=True)
        self.base = self._create_user("base@example.test", "active", "base")
        self.business = self._create_user(
            "business@example.test", "active", "business", registration_type="business"
        )
        set_publish_permission(self.business, True, self.admin)
        self.executive = self._create_user("executive@example.test", "active", "executive")
        self.other = self._create_user(
            "other@example.test", "active", "base", contact_visible=True
        )

    def _create_user(self, email, status, plan, admin=False, contact_visible=False,
                     registration_type=None):
        user_id = str(uuid.uuid4())
        with database_connection() as connection:
            connection.execute(
                """
                INSERT INTO users (id,email,password_hash,full_name,status,registration_type)
                VALUES (?,?, 'test-hash', ?, ?, ?)
                """,
                (user_id, email, email.split("@")[0], status, registration_type),
            )
            connection.execute(
                """
                INSERT INTO user_profiles (id,user_id,directory_visible,contact_visible)
                VALUES (?,?,1,?)
                """,
                (str(uuid.uuid4()), user_id, int(contact_visible)),
            )
            plan_id = connection.execute(
                "SELECT id FROM membership_plans WHERE code=?", (plan,)
            ).fetchone()["id"]
            connection.execute(
                """
                INSERT INTO user_memberships (id,user_id,plan_id,status)
                VALUES (?,?,?,'active')
                """,
                (str(uuid.uuid4()), user_id, plan_id),
            )
            if admin:
                connection.execute(
                    "INSERT INTO user_admin_roles (id,user_id,role) VALUES (?,?,'superadmin')",
                    (str(uuid.uuid4()), user_id),
                )
        return user_id

    def test_registration_creates_pending_member_without_email_verification(self):
        success, _ = register_user(
            "New Member", "new-member@example.test", "CorrectHorseBattery9",
            "CorrectHorseBattery9", "individual",
        )
        self.assertTrue(success)
        self.assertIn("OPRIA", _)
        with database_connection() as connection:
            row = connection.execute(
                """
                SELECT u.status,um.status AS membership_status,
                       mr.status AS request_status
                FROM users u JOIN user_memberships um ON um.user_id=u.id
                JOIN membership_requests mr ON mr.user_id=u.id
                WHERE u.email='new-member@example.test'
                """
            ).fetchone()
        self.assertEqual(row["status"], "pending")
        self.assertEqual(row["membership_status"], "pending")
        self.assertEqual(row["request_status"], "pending")

        success, _ = register_user(
            "Org Owner", "owner@example.test", "CorrectHorseBattery9",
            "CorrectHorseBattery9", "organization", "Example Org",
        )
        self.assertTrue(success)
        with database_connection() as connection:
            row = connection.execute(
                """
                SELECT mr.organization_id,om.status AS member_status,
                       o.status AS organization_status
                FROM membership_requests mr
                JOIN organization_members om ON om.organization_id=mr.organization_id
                JOIN organizations o ON o.id=mr.organization_id
                WHERE mr.user_id=(SELECT id FROM users WHERE email='owner@example.test')
                """
            ).fetchone()
        self.assertIsNotNone(row["organization_id"])
        self.assertEqual(row["member_status"], "pending")
        self.assertEqual(row["organization_status"], "pending")
        with database_connection() as connection:
            owner_id = connection.execute(
                "SELECT id FROM users WHERE email='owner@example.test'"
            ).fetchone()["id"]
        approve_user(self.admin, owner_id, True)
        with database_connection() as connection:
            approved = connection.execute(
                """
                SELECT u.status AS user_status,um.status AS member_status,
                       o.status AS organization_status,
                       om.status AS organization_member_status,
                       orgm.status AS organization_membership_status
                FROM users u
                JOIN user_memberships um ON um.user_id=u.id
                JOIN organization_members om ON om.user_id=u.id
                JOIN organizations o ON o.id=om.organization_id
                JOIN organization_memberships orgm ON orgm.organization_id=o.id
                WHERE u.id=?
                """,
                (owner_id,),
            ).fetchone()
        self.assertEqual(approved["user_status"], "active")
        self.assertEqual(approved["member_status"], "active")
        self.assertEqual(approved["organization_status"], "active")
        self.assertEqual(approved["organization_member_status"], "active")
        self.assertEqual(approved["organization_membership_status"], "active")

    def test_contact_is_hidden_until_accepted_connection_and_consent(self):
        initial = list_directory(self.base, "other")
        self.assertEqual(len(initial), 1)
        self.assertIsNone(initial[0]["contact_email"])
        create_connection_request(self.base, self.other, "Hello")
        request = next(
            item for item in list_connection_requests(self.other)
            if item["direction"] == "incoming"
        )
        respond_connection(self.other, request["id"], True)
        connected = list_directory(self.base, "other")
        self.assertEqual(connected[0]["contact_email"], "other@example.test")
        no_consent = self._create_user(
            "no-consent@example.test", "active", "base", contact_visible=False
        )
        create_connection_request(self.base, no_consent, "Hello")
        pending = next(
            item for item in list_connection_requests(no_consent)
            if item["direction"] == "incoming"
        )
        respond_connection(no_consent, pending["id"], True)
        self.assertIsNone(list_directory(self.base, "no-consent")[0]["contact_email"])

    def test_admin_can_manage_organizations_and_members(self):
        organization_id = save_organization({
            "name": "OPRIA Test Org", "organization_type": "company"
        }, admin_id=self.admin)
        self.assertEqual(len(list_organizations(self.admin)), 1)
        add_organization_member(self.base, organization_id, "member", admin_id=self.admin)
        members = list_organization_members(organization_id, self.base)
        self.assertEqual(members[0]["user_id"], self.base)
        set_organization_status(organization_id, "suspended", self.admin)
        self.assertEqual(list_organizations(self.admin)[0]["status"], "suspended")
        with self.assertRaises(PermissionError):
            save_organization({"name": "Unauthorized"}, admin_id=self.base)

    def test_registration_notifies_admins_and_builds_whatsapp_link(self):
        success, _ = register_user(
            "Notify Me", "notify@example.test", "CorrectHorseBattery9",
            "CorrectHorseBattery9", "business",
        )
        self.assertTrue(success)
        notifications = list_unread_notifications(self.admin)
        self.assertEqual(len(notifications), 1)
        self.assertIn("Business Partner", notifications[0]["message"])
        mark_notification_read(self.admin, notifications[0]["id"])
        self.assertEqual(list_unread_notifications(self.admin), [])
        url = build_whatsapp_url("Business Partner")
        self.assertTrue(url.startswith("https://wa.me/593993513082?text="))
        self.assertIn("Business%20Partner", url)

    def test_admin_can_delete_user_and_cleans_pending_organization(self):
        register_user(
            "Org Owner", "owner-del@example.test", "CorrectHorseBattery9",
            "CorrectHorseBattery9", "organization", "Doomed Org",
        )
        with database_connection() as connection:
            owner = connection.execute(
                "SELECT id FROM users WHERE email='owner-del@example.test'"
            ).fetchone()["id"]
        delete_user(owner, admin_id=self.admin, reason="No pagó")
        with database_connection() as connection:
            self.assertIsNone(connection.execute(
                "SELECT 1 FROM users WHERE id=?", (owner,)).fetchone())
            self.assertIsNone(connection.execute(
                "SELECT 1 FROM organizations WHERE name='Doomed Org'").fetchone())
            log = connection.execute(
                "SELECT user_id,details FROM audit_logs WHERE action='user.deleted'"
            ).fetchone()
        self.assertEqual(log["user_id"], self.admin)
        self.assertIn("No pagó", log["details"])

    def test_delete_user_is_restricted(self):
        with self.assertRaises(PermissionError):
            delete_user(self.other, admin_id=self.base)
        with self.assertRaises(ValueError):
            delete_user(self.admin, admin_id=self.admin)
        second_admin = self._create_user("admin2@example.test", "active", "base", admin=True)
        with self.assertRaises(ValueError):
            delete_user(second_admin, admin_id=self.admin)

    def test_user_with_purchases_cannot_be_deleted(self):
        with database_connection() as connection:
            resource_id = str(uuid.uuid4())
            connection.execute(
                "INSERT INTO resources (id,title,category) VALUES (?,'Curso','learning')",
                (resource_id,),
            )
            connection.execute(
                "INSERT INTO resource_purchases (id,resource_id,user_id,amount) VALUES (?,?,?,10)",
                (str(uuid.uuid4()), resource_id, self.base),
            )
        with self.assertRaises(ValueError):
            delete_user(self.base, admin_id=self.admin)
        with database_connection() as connection:
            self.assertIsNotNone(connection.execute(
                "SELECT 1 FROM users WHERE id=?", (self.base,)).fetchone())

    def test_user_can_belong_to_only_one_organization(self):
        first = save_organization({
            "name": "First Org", "organization_type": "company"
        }, admin_id=self.admin)
        second = save_organization({
            "name": "Second Org", "organization_type": "company"
        }, admin_id=self.admin)
        add_organization_member(self.base, first, "member", admin_id=self.admin)
        add_organization_member(self.base, first, "manager", admin_id=self.admin)
        with self.assertRaises(ValueError):
            add_organization_member(self.base, second, "member", admin_id=self.admin)

    def test_opportunity_visibility_uses_membership_level(self):
        with database_connection() as connection:
            for visibility in ("public", "partners", "executive", "private"):
                connection.execute(
                    """
                    INSERT INTO projects
                      (id,title,description,project_type,owner_user_id,visibility,status)
                    VALUES (?,?,?,'collaboration_opportunity',?,?,'published')
                    """,
                    (str(uuid.uuid4()), visibility, "description", self.admin, visibility),
                )
        self.assertEqual(
            {item["visibility"] for item in list_opportunities(self.base)},
            {"public"},
        )
        self.assertEqual(
            {item["visibility"] for item in list_opportunities(self.business)},
            {"public", "partners"},
        )
        self.assertEqual(
            {item["visibility"] for item in list_opportunities(self.executive)},
            {"public", "partners", "executive"},
        )

    def test_non_admin_cannot_approve_or_publish(self):
        pending_id = str(uuid.uuid4())
        with database_connection() as connection:
            connection.execute(
                """
                INSERT INTO users (id,email,password_hash,full_name,status)
                VALUES (?, 'pending-approval@example.test','hash','Pending','pending')
                """,
                (pending_id,),
            )
            project_id = str(uuid.uuid4())
            connection.execute(
                """
                INSERT INTO projects
                  (id,title,description,project_type,owner_user_id,status)
                VALUES (?, 'Queued','Description','collaboration_opportunity',?,'pending_approval')
                """,
                (project_id, self.base),
            )
        with self.assertRaises(PermissionError):
            approve_user(self.base, pending_id, True)
        with self.assertRaises(PermissionError):
            moderate_item(self.base, "opportunity", project_id, True)

    def test_event_registration_enforces_visibility(self):
        event_id = str(uuid.uuid4())
        with database_connection() as connection:
            connection.execute(
                """
                INSERT INTO events
                  (id,title,organizer_user_id,starts_at,visibility,status)
                VALUES (?, 'Executive event', ?, '2999-01-01 09:00', 'executive','published')
                """,
                (event_id, self.admin),
            )
        with self.assertRaises(PermissionError):
            register_for_event(self.base, event_id)
        self.assertEqual(register_for_event(self.executive, event_id), "registered")

    def test_submissions_are_moderated_and_private_by_default(self):
        submit_opportunity(self.business, {
            "title": "Private proposal", "description": "A test proposal"
        })
        pending = next(
            item for item in list_moderation_queue(self.admin)
            if item["kind"] == "opportunity"
        )
        self.assertEqual(pending["visibility"], "private")
        moderate_item(self.admin, "opportunity", pending["id"], True)
        self.assertTrue(any(
            item["title"] == "Private proposal"
            for item in list_opportunities(self.business)
        ))
        self.assertFalse(any(
            item["title"] == "Private proposal"
            for item in list_opportunities(self.other)
        ))

        submit_event(self.business, {
            "title": "Reviewed event",
            "starts_at": "2999-01-01 09:00",
            "visibility": "public",
        })
        pending_event = next(
            item for item in list_moderation_queue(self.admin)
            if item["kind"] == "event"
        )
        moderate_item(self.admin, "event", pending_event["id"], True)
        self.assertTrue(any(
            item["title"] == "Reviewed event" for item in list_events(self.business)
        ))

    def test_individual_cannot_publish_or_receive_publish_grant(self):
        with self.assertRaises(PermissionError):
            submit_opportunity(self.base, {"title": "X", "description": "Y"})
        with self.assertRaises(ValueError):
            set_publish_permission(self.base, True, self.admin)
        self.assertFalse(get_publishing_status(self.base)["eligible"])

    def test_business_needs_admin_grant_and_can_lose_it(self):
        partner = self._create_user(
            "partner@example.test", "active", "business", registration_type="business"
        )
        with self.assertRaises(PermissionError):
            submit_event(partner, {"title": "E", "starts_at": "2999-01-01 09:00"})
        set_publish_permission(partner, True, self.admin)
        self.assertTrue(get_publishing_status(partner)["granted"])
        submit_event(partner, {"title": "E", "starts_at": "2999-01-01 09:00"})
        set_publish_permission(partner, False, self.admin)
        with self.assertRaises(PermissionError):
            submit_event(partner, {"title": "E2", "starts_at": "2999-01-01 09:00"})
        with self.assertRaises(PermissionError):
            set_publish_permission(partner, True, self.base)

    def test_admin_changes_plan_and_requests_notify_admin_once(self):
        self.assertEqual(get_publishing_status(self.base)["plan"], "base")
        set_user_plan(self.base, "executive", self.admin)
        self.assertEqual(get_publishing_status(self.base)["plan"], "executive")
        with self.assertRaises(PermissionError):
            set_user_plan(self.base, "base", self.base)
        request_access(self.business, "publish_request")
        request_access(self.business, "publish_request")
        notes = [n for n in list_unread_notifications(self.admin)
                 if "publicar" in n["message"]]
        self.assertEqual(len(notes), 1)
    def _published_challenge(self, owner=None, visibility="public"):
        owner = owner or self.business
        challenge_id = submit_challenge(owner, {
            "title": "Reduce logistics cost", "description": "Need ideas",
            "visibility": visibility,
        })
        self.assertEqual(list_challenges(owner), [])
        moderate_item(self.admin, "challenge", challenge_id, True)
        return challenge_id

    def _partner(self, email):
        user = self._create_user(email, "active", "business", registration_type="business")
        set_publish_permission(user, True, self.admin)
        return user

    def test_challenge_requires_publish_permission_and_moderation(self):
        with self.assertRaises(PermissionError):
            submit_challenge(self.base, {"title": "T", "description": "D"})
        challenge_id = self._published_challenge()
        visible = list_challenges(self.base)
        self.assertEqual([c["id"] for c in visible], [challenge_id])
        self.assertEqual(list_challenges(self.base)[0]["status"], "published")

    def test_challenge_selection_needs_opria_and_challenger_confirmation(self):
        challenge_id = self._published_challenge()
        partner_a = self._partner("a@example.test")
        partner_b = self._partner("b@example.test")
        with self.assertRaises(PermissionError):
            submit_proposal(self.base, challenge_id, "I can help")
        with self.assertRaises(PermissionError):
            submit_proposal(self.business, challenge_id, "my own challenge")
        proposal_a = submit_proposal(partner_a, challenge_id, "Plan A")
        proposal_b = submit_proposal(partner_b, challenge_id, "Plan B")
        with self.assertRaises(ValueError):
            submit_proposal(partner_a, challenge_id, "again")

        # Nothing reaches the challenger until OPRIA shortlists it.
        self.assertEqual(list_presented_proposals(self.business), [])
        with self.assertRaises(ValueError):
            confirm_selection_as_opria(self.admin, proposal_a)
        shortlist_proposal(self.admin, proposal_a, True)
        self.assertEqual(
            [p["id"] for p in list_presented_proposals(self.business)], [proposal_a]
        )
        self.assertEqual(list_presented_proposals(partner_b), [])
        with self.assertRaises(PermissionError):
            confirm_selection_as_challenger(partner_b, proposal_a)
        with self.assertRaises(PermissionError):
            confirm_selection_as_opria(self.business, proposal_a)

        # One confirmation is not enough.
        self.assertEqual(confirm_selection_as_challenger(self.business, proposal_a), "pending")
        self.assertEqual(list_challenges(self.base)[0]["status"], "published")
        self.assertEqual(confirm_selection_as_opria(self.admin, proposal_a), "selected")
        self.assertEqual(list_challenges(self.base), [])
        with database_connection() as connection:
            statuses = {
                row["id"]: row["status"] for row in connection.execute(
                    "SELECT id,status FROM challenge_proposals"
                )
            }
        self.assertEqual(statuses[proposal_a], "selected")
        self.assertEqual(statuses[proposal_b], "discarded")

    def test_opria_project_needs_double_confirmation_to_complete(self):
        with self.assertRaises(ValueError):
            submit_opria_project(self.base, {"title": "", "description": "x", "project_type": "Otro"})
        project_id = submit_opria_project(
            self.base, {"title": "Mi app", "description": "Quiero una app",
                        "project_type": "Consultoría"},
        )
        self.assertEqual(len(list_my_opria_projects(self.base)), 1)
        self.assertEqual(list_my_opria_projects(self.other), [])
        self.assertEqual(len(list_opria_projects_for_admin(self.admin)), 1)
        with self.assertRaises(PermissionError):
            list_opria_projects_for_admin(self.base)
        with self.assertRaises(PermissionError):
            set_opria_project_status(self.base, project_id, "in_progress")
        with self.assertRaises(ValueError):
            confirm_completion_as_requester(self.base, project_id)
        set_opria_project_status(self.admin, project_id, "in_progress", "acordado por WhatsApp")
        with self.assertRaises(PermissionError):
            confirm_completion_as_requester(self.other, project_id)
        self.assertEqual(confirm_completion_as_requester(self.base, project_id), "pending")
        self.assertEqual(list_my_opria_projects(self.base)[0]["status"], "in_progress")
        # Changing status resets the confirmations.
        set_opria_project_status(self.admin, project_id, "in_progress")
        self.assertIsNone(list_my_opria_projects(self.base)[0]["requester_confirmed_at"])
        confirm_completion_as_requester(self.base, project_id)
        self.assertEqual(confirm_completion_as_opria(self.admin, project_id), "completed")
        self.assertEqual(list_my_opria_projects(self.base)[0]["status"], "completed")

    def test_opria_project_for_organization_requires_owner_or_admin(self):
        with self.assertRaises(PermissionError):
            submit_opria_project(
                self.base,
                {"title": "T", "description": "D", "project_type": "Otro"},
                organization_id="missing-org",
            )

    def test_unlisting_resets_confirmations_and_admin_can_close(self):
        challenge_id = self._published_challenge()
        partner = self._partner("c@example.test")
        proposal = submit_proposal(partner, challenge_id, "Plan")
        shortlist_proposal(self.admin, proposal, True)
        confirm_selection_as_opria(self.admin, proposal)
        shortlist_proposal(self.admin, proposal, False)
        with self.assertRaises(ValueError):
            confirm_selection_as_challenger(self.business, proposal)
        close_challenge(self.admin, challenge_id)
        with self.assertRaises(ValueError):
            submit_proposal(self._partner("d@example.test"), challenge_id, "late")

if __name__ == "__main__":
    unittest.main()
