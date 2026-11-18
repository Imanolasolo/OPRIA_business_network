-- =========================================================
-- OPRIA BUSINESS NETWORK
-- Database Schema
-- Version: 0.1.0
-- SQLite
-- =========================================================

PRAGMA foreign_keys = ON;


-- =========================================================
-- 1. USERS
-- =========================================================

CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,

    full_name TEXT NOT NULL,

    registration_type TEXT
        CHECK (registration_type IN (
            'individual', 'business', 'organization'
        )),

    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN (
            'pending', 'active', 'suspended', 'rejected'
        )),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_login TEXT
);


-- =========================================================
-- 2. USER PROFILES
-- =========================================================

CREATE TABLE IF NOT EXISTS user_profiles (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL UNIQUE,

    profile_photo TEXT,
    job_title TEXT,
    biography TEXT,

    country TEXT,
    city TEXT,

    sectors TEXT,
    specialties TEXT,
    capabilities TEXT,
    interests TEXT,

    collaboration_types TEXT,
    website TEXT,
    linkedin_url TEXT,

    directory_visible INTEGER NOT NULL DEFAULT 1
        CHECK (directory_visible IN (0, 1)),

    contact_visible INTEGER NOT NULL DEFAULT 0
        CHECK (contact_visible IN (0, 1)),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE
);


-- =========================================================
-- 3. ORGANIZATIONS
-- =========================================================

CREATE TABLE IF NOT EXISTS organizations (
    id TEXT PRIMARY KEY,

    name TEXT NOT NULL,
    legal_name TEXT,

    organization_type TEXT NOT NULL
        CHECK (organization_type IN (
            'company',
            'chamber',
            'university',
            'association',
            'institution',
            'other'
        )),

    description TEXT,

    website TEXT,
    email TEXT,
    phone TEXT,

    country TEXT,
    city TEXT,
    address TEXT,

    logo TEXT,

    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN (
            'pending',
            'active',
            'suspended',
            'rejected'
        )),

    founding_organization INTEGER NOT NULL DEFAULT 0
        CHECK (founding_organization IN (0, 1)),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- =========================================================
-- 4. ORGANIZATION MEMBERS
-- =========================================================

CREATE TABLE IF NOT EXISTS organization_members (
    id TEXT PRIMARY KEY,

    organization_id TEXT NOT NULL,
    user_id TEXT NOT NULL,

    organization_role TEXT NOT NULL DEFAULT 'member'
        CHECK (organization_role IN (
            'owner',
            'admin',
            'manager',
            'member'
        )),

    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN (
            'pending',
            'active',
            'suspended',
            'rejected'
        )),

    joined_at TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    UNIQUE (organization_id, user_id),

    FOREIGN KEY (organization_id)
        REFERENCES organizations(id) ON DELETE CASCADE,

    FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE
);


-- =========================================================
-- 5b. USER GRANTS (permissions given by OPRIA admins)
-- =========================================================

CREATE TABLE IF NOT EXISTS user_grants (
    id TEXT PRIMARY KEY,

    user_id TEXT NOT NULL,

    grant_type TEXT NOT NULL
        CHECK (grant_type IN ('publish')),

    granted_by TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    UNIQUE (user_id, grant_type),

    FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE,

    FOREIGN KEY (granted_by)
        REFERENCES users(id) ON DELETE SET NULL
);


-- =========================================================
-- 5. ADMINISTRATIVE ROLES
-- =========================================================

CREATE TABLE IF NOT EXISTS user_admin_roles (
    id TEXT PRIMARY KEY,

    user_id TEXT NOT NULL,

    role TEXT NOT NULL
        CHECK (role IN (
            'superadmin',
            'admin',
            'moderator'
        )),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    UNIQUE (user_id, role),

    FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE
);


-- =========================================================
-- 6. MEMBERSHIP PLANS
-- =========================================================

CREATE TABLE IF NOT EXISTS membership_plans (
    id TEXT PRIMARY KEY,

    code TEXT NOT NULL UNIQUE
        CHECK (code IN (
            'base',
            'business',
            'executive'
        )),

    name TEXT NOT NULL,
    description TEXT,

    price REAL NOT NULL DEFAULT 0,
    currency TEXT NOT NULL DEFAULT 'USD',

    billing_period TEXT NOT NULL DEFAULT 'monthly'
        CHECK (billing_period IN (
            'monthly',
            'yearly',
            'one_time',
            'free'
        )),

    is_active INTEGER NOT NULL DEFAULT 1
        CHECK (is_active IN (0, 1)),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- =========================================================
-- 7. INDIVIDUAL MEMBERSHIPS
-- =========================================================

CREATE TABLE IF NOT EXISTS user_memberships (
    id TEXT PRIMARY KEY,

    user_id TEXT NOT NULL,
    plan_id TEXT NOT NULL,

    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN (
            'pending',
            'active',
            'expired',
            'cancelled',
            'rejected'
        )),

    starts_at TEXT,
    expires_at TEXT,

    approved_by TEXT,
    approved_at TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE,

    FOREIGN KEY (plan_id)
        REFERENCES membership_plans(id),

    FOREIGN KEY (approved_by)
        REFERENCES users(id) ON DELETE SET NULL
);


-- =========================================================
-- 8. ORGANIZATION MEMBERSHIPS
-- =========================================================

CREATE TABLE IF NOT EXISTS organization_memberships (
    id TEXT PRIMARY KEY,

    organization_id TEXT NOT NULL,
    plan_id TEXT NOT NULL,

    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN (
            'pending',
            'active',
            'expired',
            'cancelled',
            'rejected'
        )),

    starts_at TEXT,
    expires_at TEXT,

    max_members INTEGER,

    approved_by TEXT,
    approved_at TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (organization_id)
        REFERENCES organizations(id) ON DELETE CASCADE,

    FOREIGN KEY (plan_id)
        REFERENCES membership_plans(id),

    FOREIGN KEY (approved_by)
        REFERENCES users(id) ON DELETE SET NULL
);


-- =========================================================
-- 9. ORGANIZATION BENEFIT ACCESS
-- =========================================================

CREATE TABLE IF NOT EXISTS organization_member_benefits (
    id TEXT PRIMARY KEY,

    organization_membership_id TEXT NOT NULL,

    benefit_code TEXT NOT NULL,

    enabled INTEGER NOT NULL DEFAULT 1
        CHECK (enabled IN (0, 1)),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    UNIQUE (
        organization_membership_id,
        benefit_code
    ),

    FOREIGN KEY (organization_membership_id)
        REFERENCES organization_memberships(id)
        ON DELETE CASCADE
);


-- =========================================================
-- 10. MEMBERSHIP REQUESTS
-- =========================================================

CREATE TABLE IF NOT EXISTS membership_requests (
    id TEXT PRIMARY KEY,

    user_id TEXT NOT NULL,
    organization_id TEXT,

    requested_plan TEXT NOT NULL
        CHECK (requested_plan IN (
            'base',
            'business',
            'executive'
        )),

    request_type TEXT NOT NULL DEFAULT 'application'
        CHECK (request_type IN (
            'application',
            'invitation'
        )),

    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN (
            'pending',
            'approved',
            'rejected',
            'cancelled'
        )),

    message TEXT,
    reviewed_by TEXT,
    reviewed_at TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE,

    FOREIGN KEY (organization_id)
        REFERENCES organizations(id) ON DELETE CASCADE,

    FOREIGN KEY (reviewed_by)
        REFERENCES users(id) ON DELETE SET NULL
);


-- =========================================================
-- 11. RESOURCES / MARKETPLACE
-- =========================================================

CREATE TABLE IF NOT EXISTS resources (
    id TEXT PRIMARY KEY,

    title TEXT NOT NULL,
    description TEXT,

    category TEXT NOT NULL
        CHECK (category IN (
            'learning',
            'knowledge',
            'events',
            'services'
        )),

    resource_type TEXT,

    access_type TEXT NOT NULL DEFAULT 'free'
        CHECK (access_type IN (
            'free',
            'paid',
            'included',
            'private',
            'sponsored'
        )),

    price REAL NOT NULL DEFAULT 0,
    currency TEXT NOT NULL DEFAULT 'USD',

    content_url TEXT,
    thumbnail TEXT,

    owner_user_id TEXT,
    owner_organization_id TEXT,

    visibility TEXT NOT NULL DEFAULT 'public'
        CHECK (visibility IN (
            'public',
            'members',
            'partners',
            'executive',
            'private'
        )),

    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (status IN (
            'draft',
            'pending_approval',
            'published',
            'rejected',
            'archived'
        )),

    approved_by TEXT,
    approved_at TEXT,

    published_at TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (owner_user_id)
        REFERENCES users(id) ON DELETE SET NULL,

    FOREIGN KEY (owner_organization_id)
        REFERENCES organizations(id) ON DELETE SET NULL,

    FOREIGN KEY (approved_by)
        REFERENCES users(id) ON DELETE SET NULL
);


-- =========================================================
-- 12. RESOURCE PURCHASES
-- =========================================================

CREATE TABLE IF NOT EXISTS resource_purchases (
    id TEXT PRIMARY KEY,

    resource_id TEXT NOT NULL,
    user_id TEXT NOT NULL,

    amount REAL NOT NULL,
    currency TEXT NOT NULL DEFAULT 'USD',

    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN (
            'pending',
            'paid',
            'failed',
            'refunded',
            'cancelled'
        )),

    purchased_at TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (resource_id)
        REFERENCES resources(id),

    FOREIGN KEY (user_id)
        REFERENCES users(id)
);


-- =========================================================
-- 13. CONNECTION REQUESTS
-- =========================================================

CREATE TABLE IF NOT EXISTS connection_requests (
    id TEXT PRIMARY KEY,

    requester_id TEXT NOT NULL,
    recipient_id TEXT NOT NULL,

    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN (
            'pending',
            'accepted',
            'rejected',
            'withdrawn'
        )),

    message TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CHECK (requester_id != recipient_id),

    FOREIGN KEY (requester_id)
        REFERENCES users(id) ON DELETE CASCADE,

    FOREIGN KEY (recipient_id)
        REFERENCES users(id) ON DELETE CASCADE
);


-- =========================================================
-- 14. OPRIA INTRODUCTION REQUESTS
-- =========================================================

CREATE TABLE IF NOT EXISTS introduction_requests (
    id TEXT PRIMARY KEY,

    requester_id TEXT NOT NULL,
    target_user_id TEXT,

    target_organization_id TEXT,

    purpose TEXT NOT NULL,
    message TEXT,

    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN (
            'pending',
            'under_review',
            'accepted',
            'rejected',
            'completed',
            'cancelled'
        )),

    assigned_to TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CHECK (
        target_user_id IS NOT NULL
        OR target_organization_id IS NOT NULL
    ),

    FOREIGN KEY (requester_id)
        REFERENCES users(id) ON DELETE CASCADE,

    FOREIGN KEY (target_user_id)
        REFERENCES users(id) ON DELETE SET NULL,

    FOREIGN KEY (target_organization_id)
        REFERENCES organizations(id) ON DELETE SET NULL,

    FOREIGN KEY (assigned_to)
        REFERENCES users(id) ON DELETE SET NULL
);


-- =========================================================
-- 15. PROJECTS AND OPPORTUNITIES
-- =========================================================

CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,

    title TEXT NOT NULL,
    description TEXT NOT NULL,

    project_type TEXT NOT NULL
        CHECK (project_type IN (
            'project_proposal',
            'business_need',
            'collaboration_opportunity'
        )),

    owner_user_id TEXT,
    owner_organization_id TEXT,

    category TEXT,

    objective TEXT,
    required_capabilities TEXT,

    country TEXT,
    city TEXT,

    budget REAL,
    currency TEXT DEFAULT 'USD',

    deadline TEXT,

    collaboration_type TEXT,

    visibility TEXT NOT NULL DEFAULT 'public'
        CHECK (visibility IN (
            'public',
            'partners',
            'executive',
            'private'
        )),

    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (status IN (
            'draft',
            'pending_approval',
            'published',
            'in_development',
            'completed',
            'on_hold',
            'cancelled',
            'rejected',
            'archived'
        )),

    approved_by TEXT,
    approved_at TEXT,

    published_at TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CHECK (
        owner_user_id IS NOT NULL
        OR owner_organization_id IS NOT NULL
    ),

    FOREIGN KEY (owner_user_id)
        REFERENCES users(id) ON DELETE SET NULL,

    FOREIGN KEY (owner_organization_id)
        REFERENCES organizations(id) ON DELETE SET NULL,

    FOREIGN KEY (approved_by)
        REFERENCES users(id) ON DELETE SET NULL
);


-- =========================================================
-- 16. PROJECT APPLICATIONS
-- =========================================================

CREATE TABLE IF NOT EXISTS project_applications (
    id TEXT PRIMARY KEY,

    project_id TEXT NOT NULL,

    applicant_user_id TEXT,
    applicant_organization_id TEXT,

    message TEXT,

    status TEXT NOT NULL DEFAULT 'submitted'
        CHECK (status IN (
            'submitted',
            'under_review',
            'accepted',
            'rejected',
            'withdrawn'
        )),

    reviewed_by TEXT,
    reviewed_at TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CHECK (
        applicant_user_id IS NOT NULL
        OR applicant_organization_id IS NOT NULL
    ),

    FOREIGN KEY (project_id)
        REFERENCES projects(id) ON DELETE CASCADE,

    FOREIGN KEY (applicant_user_id)
        REFERENCES users(id) ON DELETE SET NULL,

    FOREIGN KEY (applicant_organization_id)
        REFERENCES organizations(id) ON DELETE SET NULL,

    FOREIGN KEY (reviewed_by)
        REFERENCES users(id) ON DELETE SET NULL
);


-- =========================================================
-- 17. EVENTS
-- =========================================================

CREATE TABLE IF NOT EXISTS events (
    id TEXT PRIMARY KEY,

    title TEXT NOT NULL,
    description TEXT,

    event_type TEXT,

    organizer_user_id TEXT,
    organizer_organization_id TEXT,

    location TEXT,
    online_url TEXT,

    starts_at TEXT NOT NULL,
    ends_at TEXT,

    access_type TEXT NOT NULL DEFAULT 'free'
        CHECK (access_type IN (
            'free',
            'paid',
            'included',
            'private',
            'sponsored'
        )),

    price REAL NOT NULL DEFAULT 0,
    currency TEXT DEFAULT 'USD',

    capacity INTEGER,

    visibility TEXT NOT NULL DEFAULT 'public'
        CHECK (visibility IN (
            'public',
            'members',
            'partners',
            'executive',
            'private'
        )),

    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (status IN (
            'draft',
            'pending_approval',
            'published',
            'cancelled',
            'completed',
            'archived'
        )),

    approved_by TEXT,
    approved_at TEXT,
    published_at TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CHECK (
        organizer_user_id IS NOT NULL
        OR organizer_organization_id IS NOT NULL
    ),

    FOREIGN KEY (organizer_user_id)
        REFERENCES users(id) ON DELETE SET NULL,

    FOREIGN KEY (organizer_organization_id)
        REFERENCES organizations(id) ON DELETE SET NULL,

    FOREIGN KEY (approved_by)
        REFERENCES users(id) ON DELETE SET NULL
);


-- =========================================================
-- 18. EVENT REGISTRATIONS
-- =========================================================

CREATE TABLE IF NOT EXISTS event_registrations (
    id TEXT PRIMARY KEY,

    event_id TEXT NOT NULL,
    user_id TEXT NOT NULL,

    status TEXT NOT NULL DEFAULT 'registered'
        CHECK (status IN (
            'registered',
            'waitlisted',
            'attended',
            'cancelled'
        )),

    payment_status TEXT NOT NULL DEFAULT 'not_required'
        CHECK (payment_status IN (
            'not_required',
            'pending',
            'paid',
            'failed',
            'refunded'
        )),

    registered_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    UNIQUE (event_id, user_id),

    FOREIGN KEY (event_id)
        REFERENCES events(id) ON DELETE CASCADE,

    FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE
);


-- =========================================================
-- 19. MEMBERSHIP PAYMENTS
-- =========================================================

CREATE TABLE IF NOT EXISTS membership_payments (
    id TEXT PRIMARY KEY,

    user_membership_id TEXT,
    organization_membership_id TEXT,

    amount REAL NOT NULL,
    currency TEXT NOT NULL DEFAULT 'USD',

    payment_provider TEXT,
    provider_reference TEXT,

    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN (
            'pending',
            'paid',
            'failed',
            'refunded',
            'cancelled'
        )),

    paid_at TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CHECK (
        (user_membership_id IS NOT NULL
         AND organization_membership_id IS NULL)
        OR
        (user_membership_id IS NULL
         AND organization_membership_id IS NOT NULL)
    ),

    FOREIGN KEY (user_membership_id)
        REFERENCES user_memberships(id),

    FOREIGN KEY (organization_membership_id)
        REFERENCES organization_memberships(id)
);


-- =========================================================
-- 20. ORGANIZATION FOUNDING ACTIVITIES
-- =========================================================

CREATE TABLE IF NOT EXISTS founding_activities (
    id TEXT PRIMARY KEY,

    organization_id TEXT NOT NULL,

    title TEXT NOT NULL,
    description TEXT,

    activity_type TEXT,

    starts_at TEXT,
    ends_at TEXT,

    status TEXT NOT NULL DEFAULT 'planned'
        CHECK (status IN (
            'planned',
            'in_progress',
            'completed',
            'cancelled'
        )),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (organization_id)
        REFERENCES organizations(id) ON DELETE CASCADE
);


-- =========================================================
-- 21. NOTIFICATIONS
-- =========================================================

CREATE TABLE IF NOT EXISTS notifications (
    id TEXT PRIMARY KEY,

    user_id TEXT NOT NULL,

    title TEXT NOT NULL,
    message TEXT NOT NULL,

    notification_type TEXT,

    reference_type TEXT,
    reference_id TEXT,

    is_read INTEGER NOT NULL DEFAULT 0
        CHECK (is_read IN (0, 1)),

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    read_at TEXT,

    FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE CASCADE
);


-- =========================================================
-- 22. AUDIT LOG
-- =========================================================

CREATE TABLE IF NOT EXISTS audit_logs (
    id TEXT PRIMARY KEY,

    user_id TEXT,

    action TEXT NOT NULL,
    entity_type TEXT,
    entity_id TEXT,

    details TEXT,

    ip_address TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id)
        REFERENCES users(id) ON DELETE SET NULL
);


-- =========================================================
-- 23. INDEXES
-- =========================================================

CREATE INDEX IF NOT EXISTS idx_users_status
ON users(status);

CREATE INDEX IF NOT EXISTS idx_users_email
ON users(email);

CREATE INDEX IF NOT EXISTS idx_organization_members_user
ON organization_members(user_id);

CREATE INDEX IF NOT EXISTS idx_organization_members_org
ON organization_members(organization_id);

CREATE INDEX IF NOT EXISTS idx_user_memberships_user
ON user_memberships(user_id);

CREATE INDEX IF NOT EXISTS idx_user_memberships_status
ON user_memberships(status);

CREATE INDEX IF NOT EXISTS idx_org_memberships_org
ON organization_memberships(organization_id);

CREATE INDEX IF NOT EXISTS idx_resources_status
ON resources(status);

CREATE INDEX IF NOT EXISTS idx_resources_category
ON resources(category);

CREATE INDEX IF NOT EXISTS idx_projects_status
ON projects(status);

CREATE INDEX IF NOT EXISTS idx_projects_visibility
ON projects(visibility);

CREATE INDEX IF NOT EXISTS idx_project_applications_project
ON project_applications(project_id);

CREATE INDEX IF NOT EXISTS idx_connections_recipient
ON connection_requests(recipient_id);

CREATE INDEX IF NOT EXISTS idx_connections_requester
ON connection_requests(requester_id);

CREATE INDEX IF NOT EXISTS idx_introductions_status
ON introduction_requests(status);

CREATE INDEX IF NOT EXISTS idx_events_starts
ON events(starts_at);

CREATE INDEX IF NOT EXISTS idx_event_registrations_user
ON event_registrations(user_id);

CREATE INDEX IF NOT EXISTS idx_notifications_user
ON notifications(user_id, is_read);

CREATE INDEX IF NOT EXISTS idx_audit_logs_entity
ON audit_logs(entity_type, entity_id);


-- =========================================================
-- 24. INITIAL MEMBERSHIP PLANS
-- =========================================================

INSERT OR IGNORE INTO membership_plans (
    id,
    code,
    name,
    description,
    price,
    currency,
    billing_period
)
VALUES
(
    'plan_base',
    'base',
    'Base Member',
    'Free access to the OPRIA Business Network.',
    0,
    'USD',
    'free'
),
(
    'plan_business',
    'business',
    'Business Partner',
    'Advanced business networking and collaboration.',
    0,
    'USD',
    'monthly'
),
(
    'plan_executive',
    'executive',
    'Executive Partner',
    'Premium executive networking and selected opportunities.',
    0,
    'USD',
    'monthly'
);


CREATE INDEX IF NOT EXISTS idx_membership_requests_organization
ON membership_requests(organization_id);


-- =========================================================
-- CHALLENGES
-- A challenge is published by a challenger and moderated by OPRIA.
-- Proposals are shortlisted by OPRIA and presented to the challenger;
-- the winner needs BOTH confirmations (OPRIA and challenger).
-- =========================================================

CREATE TABLE IF NOT EXISTS challenges (
    id TEXT PRIMARY KEY,

    title TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT,
    required_capabilities TEXT,
    deadline TEXT,

    owner_user_id TEXT,
    owner_organization_id TEXT,

    visibility TEXT NOT NULL DEFAULT 'private'
        CHECK (visibility IN ('public', 'partners', 'executive', 'private')),

    status TEXT NOT NULL DEFAULT 'pending_approval'
        CHECK (status IN ('pending_approval', 'published', 'closed', 'rejected')),

    selected_proposal_id TEXT,

    approved_by TEXT,
    approved_at TEXT,
    published_at TEXT,
    closed_at TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (owner_user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (owner_organization_id) REFERENCES organizations(id) ON DELETE CASCADE,
    FOREIGN KEY (approved_by) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS challenge_proposals (
    id TEXT PRIMARY KEY,

    challenge_id TEXT NOT NULL,
    proposer_user_id TEXT NOT NULL,

    summary TEXT NOT NULL,
    details TEXT,

    status TEXT NOT NULL DEFAULT 'submitted'
        CHECK (status IN ('submitted', 'shortlisted', 'selected', 'discarded')),

    shortlisted_by TEXT,
    shortlisted_at TEXT,

    opria_confirmed_by TEXT,
    opria_confirmed_at TEXT,
    challenger_confirmed_by TEXT,
    challenger_confirmed_at TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    UNIQUE (challenge_id, proposer_user_id),

    FOREIGN KEY (challenge_id) REFERENCES challenges(id) ON DELETE CASCADE,
    FOREIGN KEY (proposer_user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_challenges_status ON challenges(status);
CREATE INDEX IF NOT EXISTS idx_challenge_proposals_challenge
ON challenge_proposals(challenge_id);

-- Projects requested to OPRIA (budget is discussed over WhatsApp)
CREATE TABLE IF NOT EXISTS opria_projects (
    id TEXT PRIMARY KEY,

    requester_user_id TEXT NOT NULL,
    organization_id TEXT,

    project_type TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    timeline TEXT,

    status TEXT NOT NULL DEFAULT 'requested'
        CHECK (status IN (
            'requested', 'in_conversation', 'proposal_sent',
            'in_progress', 'completed', 'discarded'
        )),

    admin_notes TEXT,

    opria_confirmed_by TEXT,
    opria_confirmed_at TEXT,
    requester_confirmed_at TEXT,
    completed_at TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (requester_user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (organization_id) REFERENCES organizations(id) ON DELETE SET NULL,
    FOREIGN KEY (opria_confirmed_by) REFERENCES users(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_opria_projects_requester
ON opria_projects(requester_user_id);
CREATE INDEX IF NOT EXISTS idx_opria_projects_status
ON opria_projects(status);

-- Public offers created and managed by OPRIA administrators.
CREATE TABLE IF NOT EXISTS showcase_offers (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL CHECK (category IN ('webinar', 'ebook', 'app', 'service')),
    provider TEXT NOT NULL,
    pricing TEXT NOT NULL CHECK (pricing IN ('free', 'paid')),
    price_cents INTEGER,
    currency TEXT,
    access_url TEXT NOT NULL DEFAULT '',
    instructions TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL CHECK (status IN ('draft', 'published')),
    created_by TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL,
    CHECK ((pricing = 'free' AND price_cents IS NULL AND currency IS NULL)
        OR (pricing = 'paid' AND price_cents > 0 AND currency IS NOT NULL)),
    CHECK (access_url <> '' OR instructions <> '')
);

CREATE INDEX IF NOT EXISTS idx_showcase_offers_status
ON showcase_offers(status, created_at);

-- Institution associates: accounts created by an institution (its CRM) whose
-- access is granted by OPRIA through users.status ('pending' until approved).
CREATE TABLE IF NOT EXISTS institution_associates (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL UNIQUE,
    organization_id TEXT NOT NULL,
    created_by TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (organization_id) REFERENCES organizations(id) ON DELETE CASCADE,
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_institution_associates_org
ON institution_associates(organization_id);


-- =========================================================
-- END OF SCHEMA
-- =========================================================