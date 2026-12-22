# EnMaaS Service Accounts — v1 Design

**Proposed behavior** · [Dashboard](#dashboard) · [Free only](#model-picker) · [Spending cap](#spending-cap) · [Monitoring](#monitoring-by-persona) · [Metering](#metering) · [API](#dashboard-api) · [End-to-end tests](#end-to-end-tests) · [v2 handoff](#v2-handoff)

Every signed-in EnMaaS user can create a personal service account (SA) for automation. Administrators can also create group SAs and link them to reusable SA policies. Each workload authenticates with its own keys. **Track who ran the request separately from whose budget pays for it.**

Human and SA keys use one format, mint endpoint and validation contract. Metering resolves the trusted `sa:<slug>` identity to determine authorization, billing and reporting. Key class is audit metadata only.

**Delivery order:** [enforcement first, dashboards second](#rollout-and-scope). The dashboard journeys below describe the complete experience.

| | Personal SA | Group SA |
| --- | --- | --- |
| Created by | Any user, including admins, for themselves | Tenant administrator for a group |
| Who pays | Owner’s existing balance, shared with direct usage and all their personal SAs | One shared balance for all SAs linked to the same policy |
| Model choices | Owner’s current effective models | Models authorized by the linked policy for that group |
| Who selects | Owner | Administrator |
| Who can manage keys | Owner or scoped administrator | Designated active group managers or scoped administrator |

```mermaid
flowchart LR
  Human[Direct use] --> B[Owner budget]
  A[Personal SA] --> B
  C[Another personal SA] --> B
  G[Group SA] --> P[Linked SA policy]
  H[Another group SA] --> P
  P --> D[Shared policy budget]
  style B fill:#e5efff,stroke:#4776ad,color:#142d4f
  style D fill:#e1f4eb,stroke:#358563,color:#153f30
```

## Dashboard

### Personal account

Open **My Account → Service accounts → Create for myself**. No group, admin approval or special role is required. Show this notice before selection and again at confirmation:

> **This service account will use your budget.** Requests count toward the same spending and token limits as your own requests and your other personal service accounts. Creating an account does not increase your allowance.

1. Enter a name and purpose. Show the generated immutable `sa:<slug>`, owner, current remaining balance and applicable token limits. Derive the owner and cost center on the server.
2. Open **Allowed models**. Choose individual models or **Free only**. Optionally set a **Monthly spending cap** within your own policy. Show the cap and shared balance side by side before saving.
3. Review the selection and save. If no models are eligible, allow creation in `pending` state with no keys and an explanation. Never interpret an empty selection as unrestricted. An exhausted dollar budget does not remove the ability to create an account or use eligible free models.
4. Open **Keys** to mint the first key. Use **Overview → Edit models** to change the subset later. Show selected and currently effective models separately, including reasons for lost access.

### Model picker

Use the same searchable dropdown when creating or editing a personal SA, group SA or reusable SA policy. Show eligible **Free** models first, then **Paid**, sorted by name within each section. Include exact IDs. Free requires verified zero effective prices for every billable dimension, including cache and reasoning where applicable. Hosting location alone is insufficient. Mark unknown rates unavailable.

- Start with nothing selected. **Free only** checks all eligible free models across pages, clears paid selections and disables paid checkboxes. Show the count including matches outside the current search. Allow unchecking individual free models. Turning the toggle off enables paid choices without selecting them.
- Save the exact IDs and `free_only`. Never silently add new models. If none are available, explain why activation is disabled. Revalidate on save; stale options require refresh and confirmation.
- At admission, a free-only SA or parent policy excludes any model that becomes paid or unpriced, even with an existing key. Show the reason in Overview. Recheck after route changes and bind the admitted rate version to settlement. A group SA cannot override its parent’s free-only restriction.

### Spending cap

Personal owners can set or edit a **Monthly spending cap** in Overview. Admins can set one on a group SA within its linked policy. Display: *“This limits what this account can spend. It doesn’t reserve funds. Your other activity can reduce what’s available.”*

| Example | Owner’s budget | CI service account |
| --- | ---: | ---: |
| Monthly limit | $100 | $20 cap |
| Spent so far | $88 including CI | $5 |
| Remaining | $12 | $15 |
| Available to CI | | **$12** |

`monthly_cap_usd` is null for no additional cap, zero for no paid calls, or a positive amount in whole cents up to the parent’s monthly limit. Reject negative or higher amounts. Paid headroom is `max(0, min(parent remaining, cap − SA spend))` when capped. Multiple caps may total more than the parent because they do not reserve funds.

Count all keys and all posted spend in the payer’s current period, including usage before a cap edit. Lowering below spend blocks further paid calls; raising or clearing a cap cannot override the parent. Reset with the parent’s period. Concurrent in-flight requests may overshoot before settlement. Show actual spend even above the cap. If the parent limit falls, enforce the lower headroom immediately.

### Admin: create a reusable policy, then a group account

1. In **Admin → Policies → Create policy**, choose **Users** or **Service accounts**. Keep existing user policies separate. For an SA policy enter name, approved groups, monthly USD limit, optional token limit and approved models via the same multi-select. Show only models the admin may grant in that tenant. Save before creating an SA. A policy can exist without any linked accounts.
2. In **Admin → Service accounts → Create for group**, select the directory group, cost center and at least one active manager from the group. Choose one active **SA policy** from the dropdown filtered to that tenant and group. Show the budget, token limit and existing linked accounts. Never default to a human role or the admin’s budget.
3. Choose a nonempty subset of the policy’s grantable models. Switching policies clears invalid choices and requires confirmation. The backend checks grant authority, policy type, revision, group scope and selected IDs on save. The group SA does not inherit the creator’s personal budget or personal model grants.
4. **Admin → Policies → Linked accounts** previews affected accounts, removed access and balances before an edit. Saving a revision affects all linked SAs. Adding a model never expands a saved subset automatically. Removing a model immediately narrows effective access. Block retirement of a linked policy until its accounts are reassigned or disabled. Missing or inactive policy denies inference.

> [!NOTE]
> **Shared policy budget:** A $100 policy funds one $100 pool across all linked accounts and approved groups. After one SA spends $30, both see $70 remaining before individual caps. Show shared headroom before linking. Adding agents or keys never increases funding. The same rule applies to token limits. Use separate policies for isolated pools and optional SA caps to constrain individual agents.

### Management and reporting

Use the same **Overview / Keys / Usage / Activity** tabs in both journeys. Owners and designated managers can edit display metadata, view scoped activity, manage keys and disable. Only administrators can change group managers, link policies, change group model selections or re-enable. Personal selection remains bounded by the owner’s rights. Ordinary group membership grants no management rights. Scope admin actions to the tenant. Enforce permissions on the server, including exports and direct links.

### Monitoring by persona

Put a **Service account spend** card on each existing usage dashboard. Selecting the card opens a filtered table; selecting a row opens a usage drill-down. Monitoring permission alone never grants access to keys or settings.

| Dashboard | What the viewer sees |
| --- | --- |
| **User · My Usage** | Direct and personal SA spend, shared budget remaining and a row for every personal SA, including unused accounts. Link to **Manage**. Show managed group SAs separately outside personal totals. |
| **Manager · Team Usage** | Direct vs personal SA spend for visible reports, grouped by person → SA. Show group SAs only for explicitly authorized groups, once per group. Respect hierarchy, country and usage visibility rules across cards, search, exports and detail. |
| **Admin · Organization Usage** | Direct, personal SA and group SA spend with a reconciled total. Filter by owner, group, cost center, policy, model and status. Surface exhausted caps and inactive accounts with historical spend. Link to account and policy details. |

Each row shows name, status, payer, spend, cap and progress, effective headroom, tokens, requests and last activity. Label **Free only**, **No SA cap** and the binding limit in text. Show last refresh and distinguish unavailable data from zero. Detail shows daily trends, model breakdown and denial reasons. Period filters change historical totals; label current balances separately.

**Reconciliation:** $20 direct + $5 CI + $3 bot = $28 spent, $72 left on a $100 owner budget. The SA subtotal is $8 of that $28. A $4 group SA makes the organization total $32, regardless of manager count. Exclude SA identities from human headcount, onboarding and geography.

## Metering

```mermaid
flowchart LR
  K[SA key] --> G[Praxis]
  G --> V[Key validation]
  V --> A[Metering: resolve SA and check model]
  A --> B[Check payer budget]
  B -->|Approved| M[Provider]
  M --> E[Usage: actor and payer]
  style A fill:#e5efff,stroke:#4776ad,color:#142d4f
```

**One resolver for options, save and inference.** The dropdown is guidance. Metering must independently authorize every request through Praxis, including direct API clients, existing keys, streaming, retries and every offered dialect. Gateway discovery (`/v1/models`) does not establish permission.

```text
personal ceiling = active catalog ∩ owner effective grants after restrictions
group ceiling    = active catalog ∩ active linked SA policy for this group
effective models = saved selection ∩ current ceiling ∩ applicable restrictions
```

1. Praxis validates the key and passes the trusted SA identity and canonical public model ID. Resolve tenant and active `service_identity` by immutable ID. Reject unknown, disabled or pending SAs. Never accept an owner, policy, payer or asserted model list from the workload.
2. Resolve the live ceiling, including AIBH restrictions for a personal owner. Require an exact, case-sensitive match in the effective set. Validate aliases before provider rewrite and recheck a different fallback model before dispatch. Reject unselected or revoked models with `403 model_not_allowed` before provider contact, including free models. A later restoration can restore a still-selected model, never an unselected one.
3. **Personal:** resolve the owner’s existing limits, credits and current spend across linked logins, direct calls and personal SAs. **Group:** resolve the linked policy’s shared spend and tokens across all linked actors. Apply [Free only](#model-picker) and the [SA spending cap](#spending-cap) alongside payer limits. Deny paid use when either monetary limit is exhausted. Approved free models still require token headroom. Distinguish model, free-only, SA cap, parent budget and token denials.
4. Return a trusted decision carrying actor ID, payer ID, resource, policy and selection versions. Bind it to the request. Before dispatch reject stale authorization versions; invalidate stale decisions across replicas on owner, role, policy, key and selection changes. If current authorization, ownership or required budget cannot be established, fail closed for SAs even when human traffic follows another outage policy.
5. On completion settle actual usage once by stable event ID against the captured payer. Preserve the actor even after rotation or policy edits. Record denials separately without inference charges. Concurrent calls share one balance; measure asynchronous overshoot. Reassignment, key rotation, disabling and recreating a personal SA cannot reset owner spend. Preserve group SA period spend across policy changes; if a lower limit is already exhausted, enforce it on the next decision.

### Storage and implementation boundaries

These tables belong to v1. Export identities, actor/payer mappings, policy links, revisions and spend history as data. Keep the subject registry in EnMaaS; v2 must have no dependency on the v1 schema.

Use a stable tenant-scoped payer ID for each policy. Editing it preserves pool spend. Relinking an SA changes only future admissions: settle in-flight requests to the captured pool, leave prior debits there and retain the SA’s period spend for its cap across pools. Keep historical policy IDs even after retirement.

Extend [`pricetag-metering` on `main`](https://github.com/redhat-et/pricetag-metering/tree/main), including [typed subjects](https://github.com/redhat-et/pricetag-metering/blob/main/internal/storage/model_access.go), [entitlements](https://github.com/redhat-et/pricetag-metering/blob/main/internal/handler/entitlements.go), [quota resolution](https://github.com/redhat-et/pricetag-metering/blob/main/internal/storage/quota.go) and [AIBH](https://github.com/redhat-et/pricetag-metering/blob/main/docs/partner-user-api.md). These are proposed additions, not deployed APIs.

| Record | Required invariants |
| --- | --- |
| `policy_subjects` + `service_accounts` | Tenant-scoped UUID, `service_identity`, immutable non-reusable `sa:<slug>`, owner type and subject, cost center, status, selection revision. Personal owner is a human; group owner is a group. Require exactly one SA policy only for group ownership. |
| SA policies | Extend the policy editor and backend with a distinct SA target type, version, allowed groups, exact models, monthly budget, token limits and status. No human assignments or automatic default role. Pin policy ID, resolve its current revision. |
| Selection and managers | Unique `(tenant, SA, model)` and `(tenant, SA, manager)` relations. Validate tenant, subject kind and active membership. Reject stale edits with `409` and reload choices. Audit revisions and actor. |
| Keys and operation journal | Store key ID, SA, class, expiry, last use, revocation state and idempotency ID. Store no plaintext. Support multiple concurrent keys and reconciliation by SA and operation. |
| Usage and aggregates | Retain `actor_subject_id`, `principal_type`, `payer_subject_id`, owner type, policy reference/version, selection version and cost-center snapshot. Index payer for quota and actor for drill-down. Update raw-event, month-spend and rollup paths together. Never add a second human usage row. |

Reserve `sa:` across human signup, directory sync and key validation before issuance. Preflight collisions. Adapt [`EnsureServiceIdentity`](https://github.com/redhat-et/pricetag-metering/blob/main/internal/storage/model_access_admin.go) to provision pending subjects transactionally. Map disabled SAs to `policy_subjects.status=inactive`. Existing human events retain their original billing attribution.

## Dashboard API

All paths below are proposed under `/api/v1`. Require the signed-in human session, CSRF protection for writes and server-side scope checks. SA keys authenticate inference only. The future BFF keeps these browser contracts and delegates lifecycle to EnMaaS control APIs.

| Resource | Operations |
| --- | --- |
| `/service-accounts/options` | GET eligible models by price class, payer limits and remaining budget; include group/policy choices for admins. Return a revision covering prices and grants. |
| `/service-accounts/usage` | GET scoped totals and paginated rows for self, team or organization. Derive allowed scope server-side; join inventory to include unused accounts. Apply visibility before aggregation. |
| `/service-accounts` | GET scoped list; POST create for self or admin-only group. Require idempotency. Derive personal owner from session. |
| `/service-accounts/{id}` | GET details and effective access; PATCH display metadata. Owner type is immutable. |
| `/service-accounts/{id}/models` | PUT exact IDs and `free_only` together after revalidation. Empty means no access. |
| `/service-accounts/{id}/cap` | PUT nullable `monthly_cap_usd` by personal owner or group admin. Persist and audit versioned settings; invalidate cached decisions without resetting spend. |
| `/service-accounts/{id}/policy` | Admin PUT atomically replaces group policy link and selected subset; preserve accrued spend. |
| `/service-accounts/{id}/owners` | Admin PUT replaces designated managers for the group. |
| `/admin/service-account-policies` | Admin GET list / POST create; GET/PUT `/{id}` for details, impact and revisioned updates; POST `/{id}/retire`. |
| `/service-accounts/{id}/keys` | GET metadata / POST mint; DELETE `/{keyID}` revokes one key. |
| `/service-accounts/{id}/disable`, `/enable` | POST disable or admin re-enable after reconciliation. |
| `/service-accounts/{id}/usage`, `/audit` | GET scoped history, including denials and pending operations. |

Personal creation example (reject owner or parent policy overrides):

```json
{"owner_type":"personal","display_name":"My CI runner","models":["model-a","model-b"],"free_only":false,"monthly_cap_usd":20,"options_revision":"17"}
```

Group creation example (policy created first; budget is read from the policy):

```json
{"owner_type":"group","display_name":"Support triage","owner_subject_id":"<group-id>","manager_subject_ids":["<manager-id>"],"cost_center":"CC-1234","sa_policy_id":"<policy-id>","models":["model-a"],"options_revision":"21"}
```

## Key lifecycle and rollback

- **Mint:** persist the intent first. Extend the existing key-service mint endpoint with `created_by` (acting human) and `key_class` (audit category), supplied by the trusted service. The validated identity remains the SA. Keep the key service authoritative; the metering journal supports reconciliation. Recheck active state, scope and grants before mint and commit the mapping and audit event before returning the key once. If recording fails, suppress the response and revoke the key. On uncertain outcome or failed compensation, block the SA, alert and reconcile inventory including unmapped keys. Require idempotent retry and inventory lookup by operation before launch.
- **Rotate:** mint a second key, verify last use, revoke the first. Both resolve to the same actor, selection and payer. Audit who acted, without secret material.
- **Disable:** atomically mark inactive and queue revocations. Deny requests even with warm validation caches. Drain pending mints and verify inventory before reporting completion. Re-enabling requires valid ownership, models, funding and new keys. Disable personal SAs on owner deactivation; remove departed group managers and disable if no eligible manager remains or the group is inactive.
- **Rollback:** stop minting and deny reserved identities on every listener before reverting UI routes. Reconcile and revoke outstanding credentials. Keep `sa:` denied throughout an outage or partial rollback; never restore human fallback. Preserve usage and audit history.

## End-to-end tests

Run the same fixtures on v1, v2 shadow and a v2-authoritative pilot. Start in a browser, use the resulting key through Praxis, then compare provider calls, metering decisions, ledger, dashboard and reports. A mock provider can demonstrate admission; verify real inference in an authorized environment separately.

| ID | Journey | Required evidence |
| --- | --- | --- |
| P1 | Ordinary user has A/B; dropdown excludes C. Select A, mint, call A/B/C. Repeat for an admin creating a personal SA. | A succeeds. B and C denied before dispatch. Server rejects a submitted C, another owner or a parent budget override. Another user cannot manage the SA. |
| D1 | Open My, Team and Organization Usage on the $28 personal + $4 group fixture. Include an unused SA, two managers and a hidden report. | Owner sees $8 SA subtotal; manager sees only authorized rows and exports; scoped admin sees $32 once. Drill-down matches ledger; monitoring alone exposes no keys. |
| D2 | In both creation flows select Free only while filtered. Uncheck one free model, save and reprice a selected model as paid. | Free first across pages. Paid choices cleared. Existing keys cannot use repriced or unchecked models. New free IDs stay unselected. |
| D3 | Cap CI at $20. Reach it across two keys with parent funds remaining. Repeat with parent exhausted first. Edit cap, replay, rotate and renew. | Lower limit wins. SA-only exhaustion leaves siblings and owner usable. Eligible free calls still work under token cap. Zero, null, above-parent and below-spend edits behave as specified. |
| P2 | Owner spends $20 directly, $5 and $3 through two SAs on a $100 cap. Replay an event and rotate a key. | One $72 balance across all three; $8 SA subtotal. Reports reconcile with no duplication. |
| P3 | Spend to the limit via SA, retry directly, then reverse the order. Test an eligible free model and token exhaustion. | Paid usage blocked across the family; selected free model remains available until token cap. Disable/recreate does not restore spend. |
| P4 | Remove a selected model through AIBH or role change with keys cached. Restore it, then remove it in the SA editor. | Next authorized decision reflects each revision on all replicas. An unselected model stays denied even after owner access expands. |
| G1 | Admin creates an SA policy for A/B, links a group SA selecting A. Attempt wrong-group, user-policy and ordinary-user creation. | Invalid links rejected. A allowed, B denied. Manager can rotate keys but cannot change policy. Manager’s personal balance unchanged. |
| G2 | Link two group SAs to one $100 policy. Spend $30 on one, add a third, cap the first at $30, then lower the pool to $20 and remove A. | All see $70 shared remaining before individual caps. Only the first hits its cap. After the edit, $30 remains posted, every SA loses paid access and A is denied for all. Verify shared token exhaustion too. Adding C never auto-selects it. |
| G3 | Relink policy, attempt retirement while linked, disable the group, remove the last manager. | No reset, dangling active link or unauthorized key use. Audit and historical cost centers preserved. |
| F1 | Fail key recording, compensation, key service during disable, identity, policy, budget and Redis separately. Roll back with cached keys. | No duplicate mint, unauthorized dispatch or human fallback. Pending operations reconcile. |
| M1 | Switch and reverse a cohort with an in-flight stream, late event and concurrent owner/SA calls. | One authoritative payer per event; identical decisions, balances and scoped reports after reconciliation. |

## v2 handoff

For group SAs, use `sa-policy:<tenant-uuid>:<policy-uuid>` as the v2 billing identity and migrate the entire pool together. Keep the SA UUID as actor. Convert policy USD limits and `monthly_cap_usd` to Budget Units at cutover using `cost_to_bu=1000000000` (one cent = 10,000,000 BU). Preserve null and zero caps separately. Token limits remain in tokens.

The [migration plan](https://github.com/noyitz/enmaas-docs/blob/docs/metering-v2-migration/plans/2026-12-21-enmaas-metering-v2-migration.md) must preserve these fixtures. Move each person and **all** their personal SAs as one billing cohort. Resolve the actor before the payer. Keep authorization in EnMaaS; pass a consistent billing identity and resource to v2 admission and settlement, with the SA actor retained for reporting. A personal SA must not get a fresh v2 user allocation. Group SAs retain their policy links. A budget flag cannot authorize an unselected model.

## Rollout and scope

1. **Enforcement core.** Preflight `sa:` collisions, reserve the namespace, then add subject resolution, typed policy APIs, live model and cap checks, shared balances, attribution and reconciliation. Block issuance until every Praxis listener, including the rollback image, denies unresolved SAs before cache or fail-open handling. Require zero stale approvals on any replica for new requests after a committed disable or revocation. Exercise P1–P4, G1–G3 and F1 through controlled API fixtures before a stage pilot.
2. **Dashboard journeys and reporting.** Add both creation flows and scoped usage views behind separate flags. Run D1–D3 and repeat the core cases through the browser in stage/dogfood. Reconcile balances before widening. Require M1 for migration cutover. Personal creation is available to all EnMaaS users at general release.

Service accounts run autonomously with API keys. Earlier federation, issuer and binding discussions are deferred to [WIF #15](https://github.com/redhat-et/enmaas-docs/pull/15). Delegated human login, token exchange, per-key budgets and outbound provider credentials are outside this design.

WIF #15 must resolve federated tokens to the same registered `sa:<slug>` subjects and reuse this resolver, payer rules and fail-closed behavior. Federation introduces no new subject format or allocation.
