# EnMaaS Service Accounts — v1 Design

**Status:** Draft for review  
**Scope:** Service-account support on the current EnMaaS v1 architecture  
**Audience:** EnMaaS, PriceTag, key service, Praxis, deployment owners  
**Updated:** 2026-12-21

## 1. Summary

Users create **personal service accounts** for their own automation. Administrators create **group service accounts** for shared workloads. Both are managed end to end in the dashboard, with their own identity, keys, model policy, budget and reporting. Personal ownership describes who manages the workload; it does not make the workload a human login or a delegated human key.

[Dashboard journeys](#5-user-facing-behavior) · [Permissions](#71-who-can-manage-a-service-account) · [API](#12-api-surface) · [Release criteria](#15-rollout)

```mermaid
flowchart LR
  U[User: My accounts] --> D[Dashboard]
  A[Admin: Group accounts] --> D
  D --> C[SA management API]
  C --> K[Key service]
  C --> P[Policy and budget]
  W[Workload] --> G[Praxis]
  G --> K
  G --> P
  G -->|Approved| M[Model]
  style D fill:#e5efff,stroke:#4776ad,color:#142d4f
  style P fill:#e1f4eb,stroke:#358563,color:#153f30
```

This design intentionally covers **v1 only**:

- API keys only.
- Autonomous service accounts only.
- Existing EnMaaS/PriceTag v1 policy, budget, and usage model.
- Stable identifiers designed so they can move to the v2 metering service later.

It deliberately does **not** include:

- Workload Identity Federation.
- OIDC login for service accounts.
- RFC 8693 token exchange.
- On-behalf-of access.
- User-owned scoped agent keys.
- Migration to the v2 metering service.
- Changes to the external model-provider credential path.

The v2 metering service is expected to be adopted later. This design avoids locking service accounts into human-only assumptions so those principals and their usage can be migrated later with minimal change.

## 2. Design principles

1. **Service accounts are first-class principals.** They are not human users and are not rows in the human directory.
2. **The key service remains the credential store.** It mints and validates keys; it does not become the policy or budget system.
3. **The metering/policy layer remains the authorization and accounting plane.** It decides which models may be used and which budget pays.
4. **Praxis remains a pass-through for identity.** It authenticates the key, forwards the identity, enforces the model policy result, and reports usage. It does not contain service-account budget logic.
5. **No human fallback.** A service account without an explicit budget or policy is denied, never treated as an ordinary human user.
6. **Reserved identity namespace.** `sa:<slug>` is reserved for service accounts and cannot be registered as a human login.
7. **Additive changes only.** Existing human keys, usage rows, and dashboards remain backward compatible.

## 3. What exists today and the gaps

### Existing v1 building blocks

The v1 policy model already has typed subjects:

- `partner_user` — human partner/SSO users.
- `group` — groups.
- `service_identity` — service identities.
- `tenant` — tenant.
- `unlinked_legacy` — legacy behavior.

These are represented in [`policy_subjects` on v1 `main`](https://github.com/redhat-et/pricetag-metering/blob/main/internal/storage/model_access.go). The existing [`EnsureServiceIdentity`](https://github.com/redhat-et/pricetag-metering/blob/main/internal/storage/model_access_admin.go) creates active subjects. Adapt it to provision pending subjects transactionally; activate only after ownership, funding and grants are committed.

The current request path is:

```text
client
  -> Praxis
  -> API-key validation
  -> entitlement/policy preflight
  -> model request
  -> usage event
  -> PriceTag
```

### Gaps blocking service accounts

| Gap | Consequence |
|---|---|
| API keys are minted and validated against a human-oriented username model | A key can resolve to a stable SA username, but the policy layer must resolve it as `service_identity`. |
| Quota and policy resolution assumes human logins and linked human logins | An `sa:*` identity must not resolve to the human default or to a person’s budget. |
| Usage has no principal metadata | Reporting cannot distinguish human and service-account traffic except by username. |
| No service-account lifecycle API | Creation, ownership, disabling, key rotation, and audit are missing. |
| No fail-closed policy for non-human identities | If the metering service is unavailable, autonomous traffic may continue when it should not. |
| No service-account dashboard/reporting views | SA spend and usage cannot be managed or attributed clearly. |
| No reserved `sa:` namespace enforcement | Human and service identities could collide. |

## 4. Goals and non-goals

### Goals

- Create, list, inspect, update, and disable service accounts.
- Assign a stable `sa:<slug>` identity and display name.
- Assign owners and a cost center.
- Bind an explicit model policy and budget to each service account.
- Mint, list, rotate, and revoke multiple API keys per service account.
- Meter usage against the service account’s policy and budget.
- Show SA usage separately from human usage.
- Exclude SAs from headcount, manager hierarchy, onboarding, and country views.
- Fail closed for service accounts when policy or budget enforcement is unavailable.
- Keep the design compatible with a later v2 migration.

### Non-goals

- WIF, OIDC, JWT validation, or federation.
- Any change to how EnMaaS authenticates humans.
- Any change to how EnMaaS authenticates to external model providers.
- Delegated access on behalf of a human.
- User-owned scoped agent keys.
- Removing or deprecating long-term API keys.
- Migrating historical usage to a new ledger.
- Rewriting the dashboard.

## 5. User-facing behavior

### 5.1 Create a service account

**Personal:** open **My Account → Service accounts → Create for myself**. Enter name, purpose and identifier, choose a permitted template and optionally narrow its models. Review the owner, cost center, effective monthly cap and models before confirming. The server derives ownership from the signed-in user and cost center from the directory. Show why creation is unavailable if eligibility, cost center or allocation is missing. No administrator is needed for a creation within the configured limits.

**Group:** open **Admin → Service accounts → Create for group**. Look up a group in the tenant directory, select at least one active group member as a manager, confirm cost center, and assign approved models and budget. Show effective access before saving. Ordinary membership alone does not authorize management.

Both forms create the identity, policy and budget together, then open the account detail page. Do not mint a key on form submission. If provisioning is incomplete, show `Pending` with a reason and disable key creation.

Example group account:

```text
Name:            Chai Bot
Identifier:      sa:chai-bot
Description:     Support triage automation
Owning group:    Support Engineering
Managers:        Alice, Bob (selected directory subjects)
Cost center:     CC-1234
Budget:          2,000 USD / month
Models:          approved support models
Status:          active
```

Rules:

- The identifier is immutable.
- The display name can change.
- Exactly one owner is required: the signed-in person or an administrator-selected group. Ownership type is immutable in v1.
- Owners, designated group managers and administrators can disable accounts they manage. Disabling revokes all managed keys.
- The SA must resolve to an explicit budget and model policy. If either is missing, the SA is denied.

### 5.2 Mint and rotate keys

Personal owners, designated group managers and administrators can mint multiple named keys from the account’s Keys tab:

```text
Key name:        ci-prod
Class:           ci
Expires:         90 days
```

```text
Key name:        nightly-batch
Class:           batch
Expires:         30 days
```

Keys are separate named credentials. Rotation is:

1. Mint `ci-prod-2`.
2. Deploy it.
3. Confirm last-used.
4. Revoke `ci-prod`.

Service-account keys remain hash-only at rest and the plaintext key is shown once.

### 5.3 Use a service account

A workload uses a normal EnMaaS API key:

```bash
curl https://api.example.com/v1/chat/completions \
  -H "Authorization: Bearer $ENMAAS_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "example-model",
    "messages": [
      {"role": "user", "content": "Summarize this support ticket."}
    ]
  }'
```

The request is treated as autonomous SA traffic. It is charged to the service account’s budget, not to a person.

### 5.4 Dashboard and reporting

- **My Account → Service accounts** separates personal accounts from group accounts the caller manages. **Admin → Service accounts** lists all accounts in the administrator’s authorized tenant, filterable by owner, group, cost center and status.
- Detail tabs: **Overview** (edit name and purpose, inspect policy and remaining budget), **Keys** (create, copy once, rotate, revoke), **Usage** (filter by model and period), **Activity** (audit and pending operations). Admins edit policy, budget and group managers here. Disable requires confirmation and shows revocation progress; only admins can re-enable after reconciliation.
- SA usage is listed separately from human usage.
- Usage shows the SA display name, owner type and owner, cost center, model, tokens, and spend.
- SA spend is excluded from headcount, manager hierarchy, country maps, and onboarding views.
- SA keys are listed separately from personal keys.

### 5.5 Leave / rotate

When a human owner leaves:

- Personal accounts are disabled when their owner becomes inactive or ineligible. Revoke keys and notify administrators.
- For a group account, remove the departing manager’s rights immediately. Other designated managers retain access. Disable and alert if the group is inactive or no eligible manager remains. An administrator can assign replacements before re-enabling.

## 6. Identity model

### 6.1 Stable service identity

Each service account has:

```text
principal_type: service_identity
subject_id:     <UUID>
external_id:    sa:<slug>
display_name:   Chai Bot
SA status:      pending | active | disabled
tenant_id:      <tenant UUID>
```

The `external_id` is also the username used by API keys. This keeps compatibility with the existing credential path:

```text
API key validate -> username: sa:chai-bot
```

The `sa:` prefix is reserved. Human login registration and SSO provisioning must reject it. Preflight existing logins for collisions. Never recycle the slug. Map SA `disabled` to `policy_subjects.status = 'inactive'` to match the existing subject constraint.

### 6.2 Service-account metadata

A small metadata table records what the typed subject cannot express cleanly:

```sql
CREATE TABLE service_accounts (
    subject_id             UUID PRIMARY KEY REFERENCES policy_subjects(subject_id),
    tenant_id              UUID NOT NULL,
    slug                   TEXT NOT NULL,
    display_name           TEXT NOT NULL,
    description            TEXT,
    owner_type             TEXT NOT NULL CHECK (owner_type IN ('personal', 'group')),
    owner_subject_id       UUID NOT NULL,
    FOREIGN KEY (subject_id, tenant_id) REFERENCES policy_subjects(subject_id, tenant_id),
    FOREIGN KEY (owner_subject_id, tenant_id) REFERENCES policy_subjects(subject_id, tenant_id),
    default_cost_center    TEXT NOT NULL,
    status                 TEXT NOT NULL DEFAULT 'pending'
                           CHECK (status IN ('pending', 'active', 'disabled')),
    created_by             TEXT NOT NULL,
    updated_by             TEXT NOT NULL,
    created_at             TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at             TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    disabled_at            TIMESTAMPTZ,
    UNIQUE (tenant_id, slug),
    UNIQUE (tenant_id, display_name, owner_subject_id)
);

CREATE TABLE service_account_owners (
    subject_id             UUID NOT NULL REFERENCES policy_subjects(subject_id),
    user_subject_id        UUID NOT NULL REFERENCES policy_subjects(subject_id),
    added_by               TEXT NOT NULL,
    added_at               TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (subject_id, user_subject_id)
);

CREATE TABLE service_account_keys (
    subject_id             UUID NOT NULL REFERENCES policy_subjects(subject_id),
    key_id                 TEXT NOT NULL,
    key_class              TEXT NOT NULL DEFAULT 'general',
    created_by             TEXT NOT NULL,
    created_at             TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    revoked_at             TIMESTAMPTZ,
    PRIMARY KEY (subject_id, key_id)
);

CREATE TABLE service_account_audit (
    id                     BIGSERIAL PRIMARY KEY,
    tenant_id              UUID NOT NULL,
    subject_id             UUID,
    actor                  TEXT NOT NULL,
    action                 TEXT NOT NULL,
    detail                 JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at             TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

This is a schema sketch. Validate subject kinds in the creation transaction: SA = `service_identity`, personal owner = active `partner_user`, group owner = active `group`. `service_account_owners` holds designated group managers only. Validate tenant and active membership on every operation. Key mappings must reference an existing SA and uniquely identify each key within its tenant. Add a durable operation journal for [mint recovery](#81-key-creation). Store no plaintext keys.

## 7. Authorization, budget, and model policy

### 7.1 Who can manage a service account

| Action | Eligible user | Designated group manager | Tenant administrator |
|---|---|---|---|
| Create for myself | Yes | As a user | As a user |
| Create for a group | No | No | Yes |
| View, edit metadata, see usage/audit, manage keys, disable | Own personal SAs | Assigned group SAs and own personal SAs | All in scope |
| Replace group managers, set cost center, approve limits/models, re-enable | No | No | Yes |

Enforce these rules server-side on every request, including direct links, exports and key operations. The session supplies actor and tenant. A workload key never grants dashboard access. Recheck eligibility before writes and enforce CSRF protection. Scope list counts and caches to the same authorization as detail reads.

### 7.2 Model policy

Each service account receives a managed policy role with:

- selected exact models, and
- no inherited human defaults. Personal model choices are bounded by the approved template and the owner’s current effective access, including AIBH restrictions. Re-evaluate on policy changes. Group policy is independently approved and does not depend on one manager’s personal grants.

The implementation can reuse the existing typed role/grant machinery rather than inventing a second model-policy engine.

If the service account has no model grants, it is denied.

### 7.3 Budget

The service account’s managed role carries its monthly budget.

Budget resolution:

```text
service_identity role budget
  -> deny if absent
```

It must not fall back to:

- a human partner role,
- the global human default,
- an owning person’s personal budget.

**Self-service guardrail (proposed):** administrators configure personal templates, a maximum number of accounts and a separate aggregate SA allocation per person. Reserve each SA limit against that allocation atomically, including concurrent creates. Never mint additional capacity by disabling and recreating accounts: retain spend against the pool through period close. Recheck funding on renewal. Missing funding blocks activation. Group accounts use an explicit approved group allocation. Neither charges the owner’s personal usage. A cost center is required; only an administrator can change it, prospectively.

### 7.4 Spend aggregation

Service-account usage is recorded with the SA’s username and stable subject identity. The quota path uses the service subject directly and does not aggregate across a person’s linked logins.

Until the ledger is widened, `sa:<slug>` remains a compatible username for usage records. The design should not rely on parsing the display name; it resolves the typed subject from `external_id = sa:<slug>`.

## 8. Key lifecycle

### 8.1 Key creation

Service-account key creation goes through the administrator/owner API, not the human self-service key page.

Requests are sent to the key service with:

```text
X-MaaS-Username: sa:<slug>
X-MaaS-Group:    ["service-account:<slug>"]
```

The key service stores the group as ordinary key metadata. The key service does not need to understand ownership.

Persist a mint intent with tenant, SA, actor and idempotency ID before contacting the key service. Recheck that the account is active and commit the key mapping and audit event before returning plaintext once. A retry must reconcile the same intent, never mint a second key or return stored plaintext.

If mint succeeds but recording fails, suppress the response and revoke the key. On timeout, ambiguous mint or failed revocation, block the SA, mark reconciliation pending and alert. Reconcile against the key service inventory by SA and operation ID, including keys absent from the local mapping. Require inventory/correlation support or an equivalent transactional guarantee before launch. Test a concurrent disable and a crash between mint and recording.

### 8.2 Key validation

The minimum identity response for v1 is:

```json
{
  "valid": true,
  "username": "sa:chai-bot",
  "groups": ["service-account:chai-bot"]
}
```

The policy layer branches on the reserved `sa:` prefix and resolves:

```text
username = sa:<slug>
  -> policy_subjects.principal_type = service_identity
  -> external_id = sa:<slug>
```

No change to key cryptography is required.

### 8.3 Rotation

Rotation:

1. Mint a new named key.
2. Verify last-used on the new key.
3. Revoke the old key.
4. Keep an audit record of key and class.

The service account can have multiple concurrent keys so rotation does not require downtime.

### 8.4 Disable

Disabling a service account:

1. atomically marks the SA `disabled`, its subject `inactive`, and records the audit event and pending revocations;
2. denies admission and new mints immediately, including for cached key identities;
3. reconciles outstanding mint intents and revokes every managed key, retrying if the key service is unavailable;
4. shows pending revocation in the dashboard until inventory confirms completion. Re-enabling requires valid owners, policy and budget, and newly minted keys.

Check active SA state on every admission independently of key validation caching. Test individual key revocation with warm caches and record its measured propagation bound. Never treat an outstanding revocation as successful.

## 9. Request path

```text
Automation client
    |
    | service-account API key
    v
Praxis
    |
    | api_key_auth
    v
Key service
    |
    | username = sa:chai-bot
    v
Praxis identity metadata
    |
    | enmaas_policy / entitlement
    v
PriceTag v1
    |
    | resolve service_identity
    | check model policy + SA budget
    v
Model provider
    |
    v
Praxis
    |
    | usage event: user = sa:chai-bot
    v
PriceTag
    |
    | store usage, charge SA budget
    v
Dashboard / admin reports
```

No new public route is needed for ordinary inference.

## 10. Fail-closed behavior

Service accounts must not continue spending when policy enforcement is unavailable.

Required behavior:

- SA feature disabled, subject pending, or unresolved key operation -> deny.
- Missing `service_identity` subject -> deny.
- Disabled SA -> deny.
- Missing model grant -> deny.
- Missing SA budget -> deny.
- Policy service unavailable -> deny for `sa:*` principals.
- Budget/quota service unavailable -> deny for `sa:*` principals.
- Identity service unavailable -> deny.

Human behavior can remain on its existing path and is decided separately. This design does not change human fail-open/fail-closed behavior.

The gateway configuration should therefore support an explicit service-account fail-closed mode. If that is not available in the current filter, the minimal change is to deny `sa:*` identities on policy lookup failure.

## 11. Usage and reporting

### 11.1 Ledger

Each usage event records:

```json
{
  "user": "sa:chai-bot",
  "group": "service-account:chai-bot",
  "model": "example-model",
  "total_tokens": 1234
}
```

Resolve the service subject by `user` and retain these dimensions in the event or a durable attribution record:

- `principal_type`,
- `principal_id`,
- `key_id` when supplied by the validator,
- `cost_center`.

Snapshot ownership type and cost center at usage time. Do not rewrite historical attribution when a group changes or a person leaves. Include SA spend once in organizational spend, separately from human totals.

### 11.2 Dashboard

Required views:

- **Service accounts** list for owners/admins.
- SA detail: personal or group owner, designated managers, cost center, budget, models, keys, last used, spend.
- SA-only usage table and summary.
- Admin view across all SAs and cost centers.

Excluded from human views:

- headcount,
- manager hierarchy,
- onboarding eligibility,
- country/region counts,
- personal quota and budget views.

### 11.3 Audit

Audit these actions with no secret material:

- SA created, updated, disabled, re-enabled,
- owners changed,
- budget or model policy changed,
- key minted, rotated, revoked,
- failed key mint,
- failed policy/budget decision.

## 12. API surface

Proposed session-authenticated dashboard API. Implement on v1 behind a stable interface; when the dashboard separates, its BFF owns the browser contract and calls the EnMaaS control APIs. Product metering v2 does not own SA lifecycle or UI.

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/v1/service-accounts` | List SAs visible to the caller |
| `GET` | `/api/v1/service-accounts/options` | Eligible templates, limits, model choices and remaining allocation; authorized group lookup for admins |
| `POST` | `/api/v1/service-accounts` | Personal: eligible caller for self; group: administrator only |
| `GET` | `/api/v1/service-accounts/{id}` | SA detail |
| `PATCH` | `/api/v1/service-accounts/{id}` | Owners, designated managers and admins can edit name and description; cost center is admin-only |
| `PUT` | `/api/v1/service-accounts/{id}/owners` | Admin replaces designated managers of a group SA |
| `PUT` | `/api/v1/service-accounts/{id}/policy` | Admin sets approved model set and budget within the allocation |
| `GET/PUT` | `/api/v1/admin/service-account-settings` | Admin manages eligibility, approved templates and allocation limits |
| `POST` | `/api/v1/service-accounts/{id}/disable` | Disable and revoke managed keys |
| `POST` | `/api/v1/service-accounts/{id}/enable` | Re-enable; administrator only |
| `GET` | `/api/v1/service-accounts/{id}/keys` | List managed keys |
| `POST` | `/api/v1/service-accounts/{id}/keys` | Mint a key |
| `DELETE` | `/api/v1/service-accounts/{id}/keys/{keyID}` | Revoke a managed key |
| `GET` | `/api/v1/service-accounts/{id}/usage` | SA-scoped usage |
| `GET` | `/api/v1/service-accounts/{id}/audit` | SA audit history |

**Create for myself:** derive the owner from the authenticated session. Reject caller-supplied owner, cost center, group, arbitrary grants or budget. Return `403` for unauthorized scope, `409` for duplicate identity or exhausted allocation, and `201` for a new account. Require idempotency on creation and minting.

```json
{
  "owner_type": "personal",
  "slug": "my-ci-runner",
  "display_name": "My CI runner",
  "description": "Build verification",
  "template_id": "ci-standard",
  "models": ["example-model-a"]
}
```

**Create for group** (admin only; use stable directory IDs):

```json
{
  "slug": "chai-bot",
  "display_name": "Chai Bot",
  "description": "Support triage automation",
  "owner_type": "group",
  "owner_subject_id": "<group-subject-uuid>",
  "manager_subject_ids": ["<member-subject-uuid>"],
  "cost_center": "CC-1234",
  "monthly_budget_usd": 2000,
  "models": ["example-model-a", "example-model-b"]
}
```

Create response:

```json
{
  "id": "0f3c2b1a-...",
  "username": "sa:chai-bot",
  "display_name": "Chai Bot",
  "status": "active",
  "owner_type": "group",
  "owner_subject_id": "<group-subject-uuid>",
  "cost_center": "CC-1234"
}
```

Key mint response is show-once and mirrors the existing key response with the SA username.

## 13. Implementation breakdown by area

### 13.1 Metering/policy service (`pricetag-metering`)

1. Migration: `service_accounts`, `service_account_owners`, `service_account_keys`, `service_account_audit`.
2. Idempotent service subject creation and allocation reservation for each owner type.
3. Reserved `sa:` namespace validation in human registration/SSO sync paths.
4. Resolve `sa:*` usernames to typed `service_identity` subjects before model policy and quota checks.
5. Ensure SA subject gets an explicit managed role with selected models and monthly budget.
6. Deny when the SA has no model grant or no budget.
7. Spend aggregation for `sa:*` usernames.
8. SA lifecycle API and authorization.
9. Key mint/list/revoke through the existing key-service client.
10. Disable cascade to managed keys.
11. Dashboard and admin queries excluding SA from human views.
12. Tests for policy, quota, migration, key lifecycle, ownership, and reporting.

### 13.2 Key service (`enmaas-api`)

Verify these contracts before enabling key creation. Implement missing capabilities in the key service:

- Mint for an SA through an authorized backend and reconcile inventory by operation ID, including uncertain outcomes.
- Preserve the existing validate contract.
- No SA-specific cryptography.

### 13.3 Praxis

Minimal changes:

- Fail closed for `sa:*` identities on entitlement/quota lookup failure, or use the existing fail-closed switch configured only for SA principals.
- Keep existing API-key auth and metering headers unchanged.

No JWT, WIF, federation, token exchange, or new credential class is added.

### 13.4 Deployment repository

- Start with issuance disabled. Expose the scoped dashboard APIs and confirm both gateway listeners apply SA admission before enabling issuance.
- Confirm network policy for the key service and metering service.
- Set the service-account fail-closed policy.
- Update deployment and operations guides.
- Add post-deploy test for an SA inference request and denial behavior.

## 14. Compatibility and migration

- Existing human API keys keep the same format, hashing, validation, and behavior.
- Existing usage rows are unchanged.
- Existing quota policy and human budget behavior are unchanged.
- Rollback order: stop new mints and deny `sa:*` at admission on every replica, including cached identities. Confirm denial before reverting the UI. Drain outstanding mint intents, revoke and reconcile all keys, then verify no active credentials remain. Keep the reserved-prefix denial in place while disabled and never roll back to a build that treats SAs as humans. If revocation fails, retain the denial and retry with an audit trail.
- The `sa:` namespace is reserved before enabling the feature so a later enable cannot collide with existing identities.
- Carry `subject_id`, `external_id`, owner type, owner subject and cost center through the [parallel migration](https://github.com/noyitz/enmaas-docs/blob/docs/metering-v2-migration/plans/2026-12-21-enmaas-metering-v2-migration.md). Both owner types map to independent SA balances. The owner remains management metadata.

## 15. Rollout

1. Schema and reserved namespace.
2. Implement fail-closed admission, policy and budget resolution before issuing any keys.
3. Implement both ownership modes, lifecycle API, key reconciliation and reporting.
4. Deliver personal and group dashboard journeys, including admin templates and allocation settings.
5. Exercise both journeys in stage, including failure and rollback tests.
6. Promote only after pilot evidence and approval. Enable group and personal creation independently.

Exit criteria:

- From the dashboard an eligible user creates a personal SA, mints a key, runs inference and sees the charge on the SA. A second user cannot view or manage it. Creating a group SA or setting an arbitrary budget as a regular user fails.
- An administrator creates a group SA in the dashboard and assigns managers. A designated manager rotates a key and sees usage; an ordinary group member cannot. Removing the manager removes access.
- Concurrent creation, disable/recreate and renewal cannot exceed the owner allocation. Verify owner departure and cost-center history.
- Simulate failed mapping after mint, failed compensating revocation, retry, and disable during key-service outage. No plaintext is returned on failure; no duplicate key is minted. Confirm reconciliation closes each pending operation.
- With a warm validation cache, disable the feature and roll back the UI. Both gateway listeners deny SA traffic throughout, including outstanding revocations. Human policy stays unchanged.
- An SA owner can mint multiple keys and revoke one without affecting the other.
- Autonomous traffic charges the SA budget.
- A disabled SA is denied.
- Missing budget or model policy denies.
- SA traffic is visible in SA reporting and absent from people metrics.

## 16. Risks and open questions

| Risk | Handling |
|---|---|
| `sa:` collision with human login | Reserve the prefix in human sync and registration before enabling |
| SA keys survive disable due to cache | Revoke managed keys and fail closed for `sa:*`; validate worst-case cache window |
| SA inherits human default budget | Explicitly deny when no SA role budget exists |
| SA appears in people metrics | Filter by `principal_type`/`sa:` prefix in human queries |
| Group membership changes | Require an active designated manager; never grant management to all members automatically |
| Multiple cost centers needed | Default cost center on the SA; per-credential cost center is a later enhancement |
| v2 migration changes policy model | Keep `service_identity` subject, stable external ID, and metadata isolated for migration |

## 17. Explicit deferrals

- Workload federation and earlier issuer, plugin and binding review threads are deferred to [WIF discussion #15](https://github.com/redhat-et/enmaas-docs/pull/15). Human dashboard sign-in stays on SSO.
- OIDC-based service-account login.
- RFC 8693 delegation and on-behalf-of access.
- User-owned scoped agent keys.
- Migrating to v2 metering.
- Outbound provider credentials.
- Fine-grained per-key budgets.

## 18. Review questions

1. Who funds personal SA allocations, and what account count, templates and aggregate limit should administrators configure?
2. Which directory source is authoritative for active group managers and offboarding?
3. Does the key service support idempotent mint and inventory reconciliation, and what individual key revocation bound can it guarantee?
