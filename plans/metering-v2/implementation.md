# Implementation cards · 21 proposed changes

[Design and index](../2026-12-21-enmaas-metering-v2-migration.md#5-delivery-plan) · [Friday runbook](rollouts.md) · [Risks](risks.md) · [Dependency graph](plan.yaml)

`Pxx` identifies a proposed review unit, not a GitHub issue. The owner is a suggested team. Use one repository per PR; split a card if implementation crosses repositories. Record actual links and dependencies in the graph. Keep new behavior disabled until its release step. Roll back an unactivated card by reverting its change; once activated, follow the linked Friday procedure.

## A · Agree on observable behavior

### P01
**Capture the UI and partner contracts** · EnMaaS + QE · [F01](rollouts.md#f01)

Inventory `main` [routes](https://github.com/redhat-et/pricetag-metering/blob/18931a9/cmd/main.go) against browser and partner callers. Record method, response fields, status, authorization, pagination, rounding, nulls and cache scope. Include non-JSON redirects and downloads. Assign each route to frontend, BFF, control API, reporting or retirement.

**Pass:** sanitized fixtures cover a user, manager, restricted user, admin, service account and anonymous visitor. Every route has a consumer or signed retirement decision. Record v1 latency and peak traffic baselines.

### P02
**Freeze the cross-service contract** · Metering + Praxis · [F03](rollouts.md#f03)

Publish versioned request, event and policy fixtures against the [CloudEvent schema](https://github.com/redhat-et/pricetag-metering/blob/6da17b0/internal/api/cloudevents.go). Define stable principal, request, attempt and event IDs. A delivery retry keeps its event ID; a second billable provider attempt gets a distinct one. Preserve the original public model and resolved billing provider.

**Pass:** Go and Rust agree on resource identity, qualified groups and expected decisions. Include the [worked example](risks.md#accounting-fixture), aliases and the proposed service account from [docs PR #13](https://github.com/redhat-et/enmaas-docs/pull/13).

## B · Separate the dashboard

### P03
**Extract the frontend** · Dashboard · [F01](rollouts.md#f01)

Move templates, styles, scripts and assets out of the metering binary. Replace embedded runtime values with a versioned BFF bootstrap response. Keep URL paths and deep links. Publish an immutable UI artifact with its own version and rollback pin.

**Pass:** build and render against fixture responses without Go metering, database access or provider credentials. Verify login, account, admin and manager screens at desktop and narrow widths.

### P04
**Establish the BFF trust boundary** · Dashboard + identity · [F01](rollouts.md#f01)

Move the browser session and OAuth routes to the BFF. Validate identity before resolving effective role, manager hierarchy, country and usage visibility. Bind cache entries to effective scope and role version. Choose an explicit fresh sign-in or a reviewed session handover when switching routes.

**Pass:** test login, callback, logout, large group claims, role changes and revoked access. A manager cannot see another team through filters, links, exports or cached results. Account keys remain accessible when only usage is hidden.

### P05
**Implement `LegacyReader`** · BFF · [F02](rollouts.md#f02)

Define `summary`, `series`, `breakdown`, `recent` and `utilization` operations with server-resolved scope, time range and pagination. Call authenticated v1 services via an internal adapter. Where v1 requires browser sessions, extract a scoped service operation rather than forwarding browser credentials. Surface unavailable data explicitly.

**Pass:** replay P01 fixtures through the BFF, including empty results and partial dependency failure. Compare status, shape and totals. A failed dependency cannot produce a misleading zero balance.

### P06
**Extract control APIs and writes** · EnMaaS / MaaS · [F02](rollouts.md#f02)

Move directory, onboarding, role grants, partner restrictions, QoS and pricing administration into independently runnable control APIs. Delegate key operations to MaaS. Preserve stable IDs and audit actors. Give each operation one writer; migrate ownership behind existing paths. Publish versioned desired policy for P10.

**Pass:** replay create, update, revoke and retry flows. An ambiguous key mint is reconciled before retry. AIBH restrictions intersect grants. Run the control service with the old metering process stopped in integration tests.

### P07
**Package independent deployments** · AppSRE + QE · [F01](rollouts.md#f01) / [F02](rollouts.md#f02)

Add separate artifact pins, readiness checks and route ownership for UI, BFF and control APIs. Preserve per-path TLS and traffic settings. Keep a route switch back to the old dashboard. Use the existing v1 ledger during this move.

**Pass:** change one artifact at a time. Browser tests cover login through an authenticated report, admin write and logout. Confirm that partner traffic does not go through session middleware.

## C · Prepare the product metering service

### P08
**Provision an isolated v2 stack** · AppSRE · [F03](rollouts.md#f03)

Render private v2 workloads, a separate PostgreSQL database and Redis instance, with backup, restore, network isolation and capacity alerts. Restrict Redis writes to v2. Account for embedded startup migrations; use one migration owner and gate readiness on success.

**Pass:** clean install, upgrade and restore work with synthetic data. Rebuild Redis from PostgreSQL and compare flags and balances. A failed migration holds rollout without touching v1.

### P09
**Authenticate every v2 caller** · Product metering · [F03](rollouts.md#f03)

Check the deployed [router](https://github.com/redhat-et/pricetag-metering/blob/6da17b0/internal/server/server.go) against the selected product identity mechanism. Bind service identity to tenant. Separate ingest, self-read, scoped reporting and management permissions. Validate tenant in payloads as well as management requests. Keep debug operations disabled.

**Pass:** a grant/deny table covers each endpoint family, including OTLP, self usage and utilization. Cross-tenant reads and writes fail. Run product tests without an EnMaaS BFF dependency.

### P10
**Reconcile pricing and limits** · Control plane · [F03](rollouts.md#f03)

Translate a consistent source snapshot into a dry-run diff of rates, budgets and policies. Create dependencies first; activate grants only after checking coverage. Map external IDs to stable v2 IDs. Reconcile changes, credits and expiry without resetting current spend. Track applied version and last error.

**Pass:** identical input produces no writes on rerun. Test old and new limits with existing spend, two people with the same allowance, missing rates, hosted exceptions and renewal. Block a policy set that charges two dollar budgets unintentionally.

### P11
**Build the comparison report** · Metering + SRE · [F04](rollouts.md#f04)

Use a common settled-through timestamp for both ledgers. Compare event IDs, attempts, counts, token dimensions, effective charges and balances. Keep delivery lag separate from permanent discrepancies. Break down differences by principal type, model, provider and policy version in restricted reports.

**Pass:** deliberately missing, duplicated, delayed and mispriced fixtures produce distinct findings. Opposite charge errors on two users cannot cancel. Alerts identify the affected release and owner without user identifiers in metric labels.

## D · Integrate Praxis

### P12
**Separate access from budget** · Praxis · [F04](rollouts.md#f04)

Resolve identity after key validation and resource after routing. Carry the same immutable context through dispatch and usage. Split access, QoS and budget results in the gateway integration. Keep v1 decisions active. Preserve explicit denial reasons and separate the model catalog from authorization.

**Pass:** linked logins share one payer; SA keys preserve their actor and resolve the payer per the [SA contract](#service-account-contract). Compare Chat Completions, Messages and Responses, stream and non-stream. An access denial always takes precedence over available budget.

### P13
**Deliver usage reliably** · Event pipeline · [F04](rollouts.md#f04)

Use durable delivery with independent acknowledgements, bounded retries, replay and a quarantine queue. Keep a single producer per destination during handover. Capture terminal usage on cancellation where available; flag missing usage. Choose CloudEvents initially. If moving to [OTLP](https://github.com/redhat-et/pricetag-metering/blob/6da17b0/internal/api/otlp.go), account for derived event IDs and partial rejections before switching.

**Pass:** restart between acknowledgements and replay the same event. Each ledger records one event, each applicable budget one debit. A v2 outage leaves v1 operating and the backlog recoverable.

### P14
**Compare admission in shadow** · Praxis · [F05](rollouts.md#f05)

Integrate the [Rust reader](https://github.com/redhat-et/pricetag-metering/blob/6da17b0/metering-admission/src/admission/client.rs). Compare the budget decision before combining it with access. Distinguish missing policy coverage, backend failure, stale state and explicit `deny`. Bound shadow work so v2 latency cannot stall v1.

**Pass:** cover `deny > over > allow`, absent flags, exact cap, Redis recovery and concurrent requests. Changes in the shadow result never change the client response.

### P15
**Select one authority per payer** · Release engineering · [F07](rollouts.md#f07)

Publish immutable authority intervals keyed by tenant and payer. Prepare a version, require acknowledgements from gateway and readers, then activate at the agreed instant. Tag events with the decision version. Reject overlapping intervals. Keep old requests bound to their original version.

**Pass:** exercise a partial configuration rollout, in-flight stream, late settlement and reversal. A stale replica must leave service rather than apply conflicting authority. No SA may proceed on missing policy or budget coverage.

## E · Replace reads and integrations

### P16
**Implement `V2Reader`** · BFF · [F06](rollouts.md#f06)

Map P05 operations to [usage buckets](https://github.com/redhat-et/pricetag-metering/blob/6da17b0/internal/api/usage.go) and utilization. Use `/my` for self, server-authorized filters for aggregate views. Fetch every page and identify monetary budgets explicitly. Use the reporting projection if the API cannot provide the required scope or isolate units.

**Pass:** compare P01 fixtures across adapters, including shared-budget `my_spent`, pagination, no budget and unavailable data. One switch restores the legacy reader before cutover.

### P17
**Preserve history and detail** · Reporting · [F06](rollouts.md#f06)

Expose v1 history through a read-only reporting API. Build the projection for details, error status, tools and list-price savings from approved fields. Split reads by P15 intervals before grouping. Maintain event-time organization and rate metadata; retain current access checks.

**Pass:** test the instant before, at and after cutover and reversal. Mixed-team totals match the sum of authorized people. A late event changes its original bucket once. Old charges survive a price update.

### P18
**Keep partner contracts stable** · Integrations · [F06](rollouts.md#f06)

Route AIR batch and per-user reports through the same authority-aware reporting API. Keep AIBH allowlist replacement, clearing, partner lifecycle and model discovery in control APIs. Preserve UUIDs, pagination, audit records and machine authorization. Shadow reads only; never repeat a mutation against two backends.

**Pass:** test empty restriction versus deletion, disabled user, historical login, paid denial and authorized hosted access. A partner caller cannot read another scope. Confirm consumer signoff.

### P19
**Replace exporter and dashboards** · SRE · [F06](rollouts.md#f06)

Move SQL-dependent exporters to supported reporting APIs or projections. Separate v1/v2 comparison panels from authoritative spend. Monitor settlement lag, unmetered records, reconciliation, admission errors and BFF latency. Measure full-page queries at representative peak volume.

**Pass:** compare totals for one mixed cohort; confirm an alert reaches its owner during a controlled dependency failure. Prove dashboards operate without querying the v1 writer.

## F · Switch and retire

### P20
**Automate cutover evidence** · QE + release engineering · [F07](rollouts.md#f07) / [F08](rollouts.md#f08)

Bundle the cohort manifest, reconciled balances, prior version and synthetic journeys into a reproducible release record. Gate activation on the [decision register](risks.md#open-decisions). Compare BFF, AIR, exporter and gateway results for the same principal. Require the SA track's evidence before selecting an SA.

**Pass:** a missing acknowledgement or unexplained difference stops activation. Rehearse forward, reverse and forward again without duplicate spend. Verify the control cohort stays on v1.

### P21
**Retire v1 metering** · EnMaaS + AppSRE · [F09](rollouts.md#f09)

Inventory remaining readers, late deliveries, jobs and routes. Freeze the v1 archive with an owner, retention policy and tested restore. Explicitly preserve the reporting API and control data. Stop the v1 consumer and rollup jobs before removing their deployment and access. Update support ownership and default release documentation.

**Pass:** the full browser → inference → settlement → reporting journey succeeds with v1 stopped, including SA and partner requests. Restore v2 and replay a test interval. Remove legacy resources only after the recovery drill passes.

## Service account contract

Use the [v1 acceptance matrix](https://github.com/noyitz/enmaas-docs/blob/docs/service-accounts-wif-plan/plans/2026-12-15-enmaas-service-accounts-v1.md#end-to-end-tests) as the common test specification. These are required changes within the numbered cards.

| Cards | Required behavior |
| --- | --- |
| P01–P06 | Capture both dashboard creation flows, shared-budget notice, searchable subset picker and admin policy editor. Preserve scoped options, revision checks and policy links through the BFF. |
| P10, P12 | Resolve the SA actor first. The EnMaaS policy service checks exact model membership in both saved selection and current ceiling, including owner restrictions for personal accounts. Check active status and policy revision on every request. Deny on unavailable state before dispatch. |
| P12–P14 | For v2 budget checks and settlement use the same trusted `identity.user` (stable owner ID for personal; namespaced SA UUID for group). Use the payer's applicable billing groups, organization and tenant. Keep workload authorization separate. Capture `actor_subject_id`, `principal_type`, owner type, policy and selection revisions as event attributes. Never turn the billing identity into a human session or use it to grant SA access. |
| P10, P15 | Never create another personal balance. Reconcile reusable group policies to stable group-SA balances, preserving accrued spend on edits. If shared pooling is selected instead, switch all linked accounts as one pool. Block promotion until G2 matches the approved choice. |
| P11, P16–P19 | Compare per actor **and** per payer. BFF and AIR report direct + personal SA usage once, with actor subtotals. Group managers get scoped reports, not personal charges. Check raw, rollup and exporter totals. |
| P20–P21 | Run P1–P4, G1–G3, D1–D3, F1 and M1 against v1, shadow v2 and an authoritative pilot. Use real API calls through Praxis and a controlled provider counter. Assert zero upstream calls for denied models. Attach evidence for each fixture before retirement. |

**D1 · Reporting.** Preserve My, Team and Organization Usage cards and drill-downs. Join authorized account inventory to actor-level spend, including unused accounts. Reconcile totals by payer before paging. Test manager visibility and exports separately from SA management rights.

**D2 · Free only.** Return verified free models first. Carry the exact selection, free-only flag and price revision from the dashboard through the control APIs. Recheck rates before dispatch and test a price change on an existing key. No charge may appear for a free-only request.

**D3 · SA sub-budget.** A payer-level Redis flag cannot distinguish sibling SAs. Keep a separate actor cap check in the EnMaaS control plane. Build a per-tenant, SA and period counter from settled monetary charges, deduplicated by event ID. This is a projection of the payer debit, never a second bill. Require a supported settlement feed or equivalent reconcilable API before switching. Hold capped paid calls when counter freshness cannot be verified. Rebuild and compare counters on switch and reversal, including late events. Block promotion if cap enforcement, zero-cap semantics or balance parity is missing.

**CI split:** run resolver and accounting fixtures on every relevant PR. In isolated stage, run the browser → key → Praxis → provider → event → report journey. In shadow compare both verdicts without changing the response. In the pilot verify actual denials and balances, including a new personal SA created after switch and after reversal. A skipped case is not a pass.
