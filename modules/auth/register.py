
import re
import sqlite3
import uuid
import bcrypt

import streamlit as st

from config import PASSWORD_MIN_LENGTH, PASSWORD_MAX_BYTES, PASSWORD_HASH_ROUNDS
from database.connection import get_connection
from database_operations.notifications import (
    build_whatsapp_url,
    notify_admins_of_registration,
)
from translations import t


EMAIL_PATTERN = re.compile(
    r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
)

def normalize_email(email):
    return (email or "").strip().lower()


def validate_email(email):
    return bool(EMAIL_PATTERN.fullmatch(normalize_email(email)))


def validate_password(password, confirmation):
    if not password:
        return False, "Enter a password."

    if len(password) < PASSWORD_MIN_LENGTH:
        return False, (
            f"Password must contain at least {PASSWORD_MIN_LENGTH} characters."
        )

    if len(password.encode("utf-8")) > PASSWORD_MAX_BYTES:
        return False, "Password cannot exceed 72 UTF-8 bytes."

    if password != confirmation:
        return False, "Passwords do not match."

    return True, None


def register_user(
    full_name,
    email,
    password,
    confirmation,
    registration_type,
    organization_name="",
    organization_type="company",
):
    full_name = (full_name or "").strip()
    email = normalize_email(email)

    if not full_name:
        return False, "Enter your full name."

    if not validate_email(email):
        return False, "Enter a valid email address."

    valid, error = validate_password(password, confirmation)

    if not valid:
        return False, error

    if registration_type not in ("individual", "business", "organization"):
        return False, "Invalid registration type."

    if registration_type == "organization":
        organization_name = (organization_name or "").strip()

        if not organization_name:
            return False, "Enter the organization name."

        allowed_types = (
            "company",
            "chamber",
            "university",
            "association",
            "institution",
            "other",
        )

        if organization_type not in allowed_types:
            return False, "Invalid organization type."

    plan_code = (
        "business"
        if registration_type == "business"
        else "base"
    )

    password_hash = bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt(rounds=PASSWORD_HASH_ROUNDS),
    ).decode("utf-8")

    connection = get_connection()
    user_id = str(uuid.uuid4())

    try:
        connection.execute("BEGIN IMMEDIATE")

        existing = connection.execute(
            "SELECT id FROM users WHERE email = ? LIMIT 1",
            (email,),
        ).fetchone()

        if existing:
            connection.rollback()
            return False, "An account with this email already exists."

        plan = connection.execute(
            """
            SELECT id
            FROM membership_plans
            WHERE code = ? AND is_active = 1
            LIMIT 1
            """,
            (plan_code,),
        ).fetchone()

        if not plan:
            connection.rollback()
            return False, "The requested membership plan is unavailable."

        connection.execute(
            """
            INSERT INTO users (
                id,
                email,
                password_hash,
                full_name,
                registration_type,
                status
            )
            VALUES (?, ?, ?, ?, ?, 'pending')
            """,
            (user_id, email, password_hash, full_name, registration_type),
        )

        connection.execute(
            """
            INSERT INTO user_profiles (id, user_id)
            VALUES (?, ?)
            """,
            (str(uuid.uuid4()), user_id),
        )

        connection.execute(
            """
            INSERT INTO user_memberships (
                id,
                user_id,
                plan_id,
                status
            )
            VALUES (?, ?, ?, 'pending')
            """,
            (str(uuid.uuid4()), user_id, plan["id"]),
        )

        connection.execute(
            """
            INSERT INTO membership_requests (
                id,
                user_id,
                requested_plan,
                request_type,
                status
            )
            VALUES (?, ?, ?, 'application', 'pending')
            """,
            (str(uuid.uuid4()), user_id, plan_code),
        )

        if registration_type == "organization":
            organization_id = str(uuid.uuid4())

            connection.execute(
                """
                INSERT INTO organizations (
                    id,
                    name,
                    legal_name,
                    organization_type,
                    status,
                    founding_organization
                )
                VALUES (?, ?, ?, ?, 'pending', 0)
                """,
                (
                    organization_id,
                    organization_name,
                    organization_name,
                    organization_type,
                ),
            )

            connection.execute(
                """
                INSERT INTO organization_members (
                    id,
                    organization_id,
                    user_id,
                    organization_role,
                    status
                )
                VALUES (?, ?, ?, 'owner', 'pending')
                """,
                (str(uuid.uuid4()), organization_id, user_id),
            )

            connection.execute(
                """
                UPDATE membership_requests
                SET organization_id = ?
                WHERE user_id = ? AND status = 'pending'
                """,
                (organization_id, user_id),
            )

            organization_plan = connection.execute(
                """
                SELECT id
                FROM membership_plans
                WHERE code = 'business' AND is_active = 1
                LIMIT 1
                """
            ).fetchone()

            if not organization_plan:
                raise ValueError("Business organization plan is unavailable.")

            connection.execute(
                """
                INSERT INTO organization_memberships (
                    id,
                    organization_id,
                    plan_id,
                    status
                )
                VALUES (?, ?, ?, 'pending')
                """,
                (str(uuid.uuid4()), organization_id, organization_plan["id"]),
            )

        notify_admins_of_registration(
            connection, user_id, full_name, registration_type
        )

        connection.commit()

    except ValueError as error:
        connection.rollback()
        return False, str(error)

    except sqlite3.IntegrityError:
        connection.rollback()
        return False, "Registration could not be completed."

    except sqlite3.Error:
        connection.rollback()
        return False, "A database error occurred during registration."

    finally:
        connection.close()

    return (
        True,
        "Registration submitted. OPRIA will review your account before access is activated.",
    )


def localized_registration_message(message):
    messages = {
        "Enter a password.": "auth.enter_password",
        f"Password must contain at least {PASSWORD_MIN_LENGTH} characters.": "auth.short_password",
        "Password cannot exceed 72 UTF-8 bytes.": "auth.long_password",
        "Passwords do not match.": "auth.password_mismatch",
        "Enter your full name.": "auth.enter_name",
        "Enter a valid email address.": "auth.invalid_email",
        "Invalid registration type.": "auth.invalid_registration",
        "Enter the organization name.": "auth.enter_organization",
        "Invalid organization type.": "auth.invalid_organization",
        "An account with this email already exists.": "auth.duplicate",
        "The requested membership plan is unavailable.": "auth.plan_unavailable",
        "Business organization plan is unavailable.": "auth.business_plan_unavailable",
        "Registration could not be completed.": "auth.registration_error",
        "A database error occurred during registration.": "auth.database_error",
        "Registration submitted. OPRIA will review your account before access is activated.": "auth.registration_success",
    }
    return t(messages[message], length=PASSWORD_MIN_LENGTH)


def render_register():
    st.markdown(f"### :red[:material/person_add:] {t('auth.create')}")

    registration_labels = {
        "individual": "Individual Member",
        "business": "Business Partner",
        "organization": "Organization",
    }
    displayed_registration_labels = {
        value: t(f"auth.{value}") for value in registration_labels
    }

    registration_type = st.radio(
        t("auth.type"),
        list(registration_labels),
        format_func=displayed_registration_labels.__getitem__,
        key="registration_type",
    )

    organization_name = ""
    organization_type = "company"

    if registration_type == "individual":
        st.info(t("auth.individual_info"))

    elif registration_type == "business":
        st.info(t("auth.business_info"))

    else:
        st.info(t("auth.organization_info"))

    with st.form("registration_form"):

        full_name = st.text_input(t("auth.full_name"), key="registration_full_name")
        email = st.text_input(t("auth.email"), key="registration_email")

        if registration_type == "organization":
            organization_name = st.text_input(t("auth.organization_name"), key="registration_org_name")

            organization_types = [
                "company", "chamber", "university", "association", "institution", "other",
            ]
            organization_type_labels = {
                value: t(f"auth.{value}") for value in organization_types
            }
            organization_type = st.selectbox(
                t("auth.organization_type"),
                organization_types,
                format_func=organization_type_labels.__getitem__,
                key="registration_org_type",
            )

        password = st.text_input(t("auth.password"), type="password", key="registration_password")
        confirmation = st.text_input(t("auth.confirm"), type="password", key="registration_confirmation")

        accepted = st.checkbox(
            t("auth.terms"), key="registration_terms"
        )

        submitted = st.form_submit_button(
            t("auth.create"),
            use_container_width=True,
            type="primary",
        )

        if submitted:

            if not accepted:
                st.warning(t("auth.terms_required"))
            else:
                success, message = register_user(
                    full_name=full_name,
                    email=email,
                    password=password,
                    confirmation=confirmation,
                    registration_type=registration_type,
                    organization_name=organization_name,
                    organization_type=organization_type,
                )

                if success:
                    st.success(localized_registration_message(message))
                    st.session_state["registration_whatsapp_url"] = build_whatsapp_url(
                        registration_labels[registration_type]
                    )
                else:
                    st.error(localized_registration_message(message))

    whatsapp_url = st.session_state.get("registration_whatsapp_url")
    if whatsapp_url:
        st.info(t("auth.last_step"))
        st.link_button(
            t("auth.whatsapp"),
            whatsapp_url,
            icon=":material/chat:",
            type="primary",
            use_container_width=True,
        )

    st.divider()

    if st.button(t("auth.already")):
        st.session_state["current_view"] = "login"
        st.rerun()

    if st.button(t("auth.back_home")):
        st.session_state["current_view"] = "landing"
        st.rerun()
