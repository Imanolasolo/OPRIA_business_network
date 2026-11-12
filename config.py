# =========================================================
# OPRIA BUSINESS NETWORK
# Application Configuration
# config.py
# =========================================================

import os

from pathlib import Path
from dotenv import load_dotenv


# =========================================================
# BASE DIRECTORIES
# =========================================================

BASE_DIR = Path(__file__).resolve().parent

DATABASE_DIR = BASE_DIR / "database"
MODULES_DIR = BASE_DIR / "modules"
ASSETS_DIR = BASE_DIR / "assets"

IMAGES_DIR = ASSETS_DIR / "images"
LOGO_DIR = IMAGES_DIR / "logos"
STYLES_DIR = ASSETS_DIR / "styles"


# =========================================================
# ENVIRONMENT VARIABLES
# =========================================================

ENV_FILE = BASE_DIR / ".env"

load_dotenv(ENV_FILE)


# =========================================================
# APPLICATION INFORMATION
# =========================================================

ENVIRONMENT = os.getenv(
    "ENVIRONMENT",
    "development"
).strip().lower()

DEBUG = os.getenv(
    "DEBUG",
    "true" if ENVIRONMENT == "development" else "false"
).strip().lower() in ("true", "1", "yes", "on")

APP_NAME = os.getenv(
    "APP_NAME",
    "OPRIA Business Network"
)

APP_VERSION = "0.1.0"

APP_DESCRIPTION = (
    "A curated business network connecting "
    "organizations, professionals and opportunities."
)

# =========================================================
# DATABASE CONFIGURATION
# =========================================================

DEFAULT_DATABASE_PATH = (
    DATABASE_DIR / "opria_business_network.db"
)

DATABASE_PATH = Path(
    os.getenv(
        "DATABASE_PATH",
        str(DEFAULT_DATABASE_PATH)
    )
).expanduser()

# Relative paths are resolved from the project directory.
if not DATABASE_PATH.is_absolute():
    DATABASE_PATH = BASE_DIR / DATABASE_PATH

DATABASE_TIMEOUT = float(
    os.getenv("DATABASE_TIMEOUT", "30")
)


# =========================================================
# SECURITY CONFIGURATION
# =========================================================

SECRET_KEY = os.getenv(
    "SECRET_KEY",
    ""
).strip()

PASSWORD_MIN_LENGTH = 8

# bcrypt only processes the first 72 bytes.
PASSWORD_MAX_BYTES = 72

PASSWORD_HASH_ROUNDS = int(
    os.getenv("PASSWORD_HASH_ROUNDS", "12")
)

SESSION_TIMEOUT_MINUTES = int(
    os.getenv("SESSION_TIMEOUT_MINUTES", "60")
)

MAX_LOGIN_ATTEMPTS = int(
    os.getenv("MAX_LOGIN_ATTEMPTS", "5")
)

LOGIN_LOCKOUT_MINUTES = int(
    os.getenv("LOGIN_LOCKOUT_MINUTES", "15")
)

# International format, digits only (no "+").
WHATSAPP_NUMBER = os.getenv("WHATSAPP_NUMBER", "593993513082")


# =========================================================
# MEMBERSHIP PLANS
# =========================================================

MEMBERSHIP_PLANS = {
    "base": {
        "code": "base",
        "name": "Base Member",
        "requires_approval": False
    },

    "business": {
        "code": "business",
        "name": "Business Partner",
        "requires_approval": True
    },

    "executive": {
        "code": "executive",
        "name": "Executive Partner",
        "requires_approval": True
    }
}


# =========================================================
# USER ACCOUNT STATUS
# =========================================================

USER_STATUSES = [
    "pending",
    "active",
    "suspended",
    "rejected"
]


# =========================================================
# MEMBERSHIP STATUS
# =========================================================

MEMBERSHIP_STATUSES = [
    "pending",
    "active",
    "expired",
    "cancelled",
    "rejected"
]


# =========================================================
# MEMBERSHIP REQUEST STATUS
# =========================================================

MEMBERSHIP_REQUEST_STATUSES = [
    "pending",
    "approved",
    "rejected",
    "cancelled"
]


# =========================================================
# ORGANIZATION ROLES
# =========================================================

ORGANIZATION_ROLES = [
    "owner",
    "admin",
    "manager",
    "member"
]


# =========================================================
# OPRIA ADMINISTRATIVE ROLES
# =========================================================

ADMIN_ROLES = [
    "superadmin",
    "admin",
    "moderator"
]


# =========================================================
# ORGANIZATION TYPES
# =========================================================

ORGANIZATION_TYPES = [
    "company",
    "chamber",
    "university",
    "association",
    "institution",
    "other"
]


# =========================================================
# ORGANIZATION STATUS
# =========================================================

ORGANIZATION_STATUSES = [
    "pending",
    "active",
    "suspended",
    "rejected"
]


# =========================================================
# WORKSPACES
# =========================================================

WORKSPACES = [
    "personal",
    "organization",
    "admin"
]


# =========================================================
# PROJECT VISIBILITY
# =========================================================

PROJECT_VISIBILITY = [
    "public",
    "partners",
    "executive",
    "private"
]


# =========================================================
# PROJECT STATUS
# =========================================================

PROJECT_STATUSES = [
    "draft",
    "pending_approval",
    "published",
    "in_development",
    "completed",
    "on_hold",
    "cancelled",
    "rejected",
    "archived"
]


# =========================================================
# RESOURCE ACCESS
# =========================================================

RESOURCE_ACCESS_TYPES = [
    "free",
    "paid",
    "included",
    "private",
    "sponsored"
]


# =========================================================
# RESOURCE VISIBILITY
# =========================================================

RESOURCE_VISIBILITY = [
    "public",
    "members",
    "partners",
    "executive",
    "private"
]


# =========================================================
# REGISTRATION CONFIGURATION
# =========================================================

ALLOW_PUBLIC_REGISTRATION = True

DEFAULT_INDIVIDUAL_MEMBERSHIP = "base"

DEFAULT_NEW_USER_STATUS = "pending"

DEFAULT_ORGANIZATION_STATUS = "pending"

DEFAULT_ORGANIZATION_MEMBER_STATUS = "pending"


# =========================================================
# INTERFACE CONFIGURATION
# =========================================================

PAGE_TITLE = APP_NAME

PAGE_ICON = "🌐"

PAGE_LAYOUT = "wide"

SIDEBAR_STATE = "expanded"


# =========================================================
# UPLOAD CONFIGURATION
# =========================================================

MAX_UPLOAD_SIZE_MB = 10

ALLOWED_IMAGE_EXTENSIONS = [
    "png",
    "jpg",
    "jpeg",
    "webp"
]

ALLOWED_DOCUMENT_EXTENSIONS = [
    "pdf",
    "doc",
    "docx",
    "xls",
    "xlsx",
    "ppt",
    "pptx"
]


# =========================================================
# VALIDATION
# =========================================================

def validate_configuration():
    """
    Validates the essential application configuration.

    Raises:
        ValueError when a required configuration is invalid.
    """

    errors = []

    if ENVIRONMENT not in (
        "development",
        "production",
        "testing"
    ):
        errors.append(
            "ENVIRONMENT must be development, production or testing."
        )

    if DATABASE_TIMEOUT <= 0:
        errors.append(
            "DATABASE_TIMEOUT must be greater than zero."
        )

    if PASSWORD_MIN_LENGTH < 8:
        errors.append(
            "PASSWORD_MIN_LENGTH cannot be lower than 8."
        )

    if PASSWORD_MAX_BYTES != 72:
        errors.append(
            "PASSWORD_MAX_BYTES must be 72 when using bcrypt."
        )

    if SESSION_TIMEOUT_MINUTES <= 0:
        errors.append(
            "SESSION_TIMEOUT_MINUTES must be greater than zero."
        )

    if MAX_LOGIN_ATTEMPTS < 1:
        errors.append(
            "MAX_LOGIN_ATTEMPTS must be at least 1."
        )

    if ENVIRONMENT == "production":

        if not SECRET_KEY:
            errors.append(
                "SECRET_KEY must be configured in production."
            )

        elif len(SECRET_KEY) < 32:
            errors.append(
                "SECRET_KEY must contain at least 32 characters."
            )

    if errors:
        raise ValueError(
            "Configuration errors:\n- "
            + "\n- ".join(errors)
        )

    return True


# =========================================================
# DIRECTORY INITIALIZATION
# =========================================================

def initialize_directories():
    """
    Creates the directories required by the application.
    """

    directories = [
        DATABASE_DIR,
        ASSETS_DIR,
        IMAGES_DIR,
        LOGO_DIR,
        STYLES_DIR
    ]

    for directory in directories:
        directory.mkdir(
            parents=True,
            exist_ok=True
        )


# =========================================================
# END OF CONFIGURATION
# =========================================================