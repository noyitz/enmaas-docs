# EnMaaS metering: moving from v1 to v2

**Proposed design · 21 implementation PRs · 9 Friday release steps**

[Dashboard split](#2-preserve-the-dashboard-contract) · [Request flow](#3-inference-and-accounting) · [Delivery plan](#5-delivery-plan) · [Rollback](#6-gono-go-and-rollback)

**Go deeper:** [21 PR specifications](metering-v2/implementation.md) · [Friday runbook](metering-v2/rollouts.md) · [Risk register and decisions](metering-v2/risks.md) · [AI review guide](metering-v2/risks.md#review-protocol) · [Machine-readable dependency map](metering-v2/plan.yaml)

Move the existing dashboard behind an independently deployed **Backend for Frontend (BFF)** first. Run v2 alongside v1, compare both on the same requests, then switch budget decisions by cohort. Users keep their URLs, keys and history. The product gets a headless metering service it can deploy without EnMaaS.

> [!IMPORTANT]
> **What “v2 is primary” means:** v2 sets the balance used for admission, settles new usage and supplies current reporting for every principal. The old metering process can stop. The repository already defaults to `v2`; changing a branch name or an image tag does not accomplish this migration.

## 1. Target architecture

**Two paths share one ledger.** Inference clients call Praxis directly. Praxis checks access and budget before dispatch, then reports actual usage to v2. The dashboard reads that usage through the BFF. A dashboard outage must not interrupt inference.

```mermaid
flowchart LR
  Clients[Apps and agents] --> P[Praxis AI gateway]
  P -->|Allowed requests| Models[Hosted and frontier models]
  P -->|Validate key| MaaS[MaaS]
  P -->|Access and QoS| CP[EnMaaS control APIs]
  P -->|Read before dispatch| R[(Redis flags)]
  P -.->|Final usage via relay| V2[Metering v2]
  V2 -->|Publish| R
  V2 --> DB[(PostgreSQL ledger)]
  UI[Dashboard] --> BFF[EnMaaS BFF]
  BFF -->|Usage and balances| V2
  BFF --> CP
  Partners[AIR / AIBH] --> CP
  CP -->|Policy sync and reports| V2
  CP --> H[(Historical reports)]
  style P fill:#fff1d6,stroke:#bb8024,color:#50330a
  style BFF fill:#e5efff,stroke:#4776ad,color:#142d4f
  style V2 fill:#e1f4eb,stroke:#358563,color:#153f30
```

**Inside Praxis:** `api_key_auth` resolves identity → `intelligent_route` selects the model and provider → `enmaas_policy` checks access and QoS alongside the v2 Rust admission reader → Praxis dispatches to the provider. On the response path, `token_count` supplies usage to the event relay. The Rust reader and relay are proposed integrations. [Request sequence](#3-inference-and-accounting) · [Praxis PRs](metering-v2/implementation.md#p12)

| Owner | Deployment and contract |
| --- | --- |
| Praxis / gateway | Enforce access and budget independently on both API dialects. Carry the same principal and resource through routing, admission and accounting, including streamed responses. |
| Dashboard team | Extract HTML, JS, CSS and templates into a versioned frontend artifact. Serve through the existing origin, with protected pages behind the session gate. Browser calls only the BFF. |
| EnMaaS | Deploy the BFF separately. It owns OIDC, sessions, CSRF, user/manager/admin scope, visibility rules, response shaping and scoped caching. It has no metering database credentials. |
| EnMaaS / MaaS | Extract the remaining control APIs from `main`: onboarding, directory, keys through MaaS, model access, QoS, policy administration, partner contracts and historical reports. Share business logic across BFF and partner callers through APIs. |
| Product metering | v2 owns rates, budgets, budget policies, settlement, utilization, its PostgreSQL ledger and Redis admission state. EnMaaS-specific screens, SSO and partner contracts stay outside its release. |

Keep the BFF contract portable to the MaaS Portal. Agree on shared client types with the MaaS BFF team now; replacing the EnMaaS UI can follow independently. **Separation test:** upgrade the UI without rebuilding v2, then upgrade v2 without rebuilding the UI. Product CI must run v2 without either frontend component.

## 2. Preserve the dashboard contract

First capture v1 request/response fixtures and permissions. Put `LegacyReader` and `V2Reader` behind the same BFF interface. Initially serve v1 responses and compare v2 in the background. Switch each view independently. Keep external paths stable; the internal calls below use the `/api/v1` prefix.

| Existing surface | How the BFF supplies it |
| --- | --- |
| `/me/usage/summary`, `/models`, `/timeline` | `/my/usage` with `range=mtd`, `group_by=model` or `granularity=day`; `/my/utilization` for limits and remaining balances. Map `my_spent` separately from shared spend. |
| `/dashboard/*`, manager reports | `/usage` and `/utilization` with server-derived scope. Page through all results. For a manager, resolve permitted reports first; never return a tenant-wide result and hide rows in JS. |
| Tools, geography, cost centers, recent requests, errors | Capture approved event attributes and directory snapshots. Use `group_by=attr:tool` for aggregates. Maintain a scoped reporting projection for event detail, failures and unsupported joins. |
| Pricing, savings, admin writes | Show frozen effective charges alongside the EnMaaS list-price baseline. Control APIs validate and audit edits; a reconciler publishes versioned rates and policies to v2. Show pending/failed sync instead of false success. |
| Account, welcome, manager hierarchy, routing, keys | BFF calls control APIs. Preserve onboarding, logout and role checks. AIR reports, AIBH restrictions and partner user/key APIs retain their existing machine-authenticated contracts outside the browser BFF. |

**Example:** a user opens My Usage across the cutover. The BFF resolves their stable identity, splits the requested range at their recorded cutover instant, reads v1 history before it and v2 from it onward, then returns the existing chart format. Use half-open intervals, the same timezone and bucket boundaries. Never sum both copies of a mirrored event. For mixed cohorts, aggregate by principal and authority interval **before** combining team totals. Cache by tenant, caller, effective scope, policy version, source version and query.

## 3. Inference and accounting

```mermaid
flowchart LR
  P[Praxis] -->|Access and QoS| A[Control APIs]
  P -->|Read budget flags| R[(Redis)]
  P -->|Allowed request| M[Model]
  P -->|Final usage| E[Durable event delivery]
  E --> V[Metering v2]
  V -->|Publish flags| R
  E -.->|Migration only| L[v1 ledger]
  style V fill:#e1f4eb,stroke:#358563,color:#153f30
```

1. **Before dispatch:** Praxis validates the key. Resolve all linked logins to one stable principal and capture tenant, groups, organization and the canonical `{model, provider}` after routing. Reuse that exact snapshot for admission and accounting. Keep role grants, AIBH restrictions and QoS independent of budget. Extract v1’s combined entitlement check so its dollar verdict cannot veto a v2 cohort.
2. **Admission:** integrate the Rust `metering-admission` crate with read-only Redis access. `deny` blocks, `over` follows the approved soft-overage policy, `allow` proceeds only if access permits. Missing flags can mean unlimited; verify expected policy coverage separately. Keep v1 authoritative in shadow. On a backend error use a reconciled v1 fallback for humans during migration; otherwise return a controlled unavailable response. Service accounts fail closed.
3. **After dispatch:** publish one terminal record per billable request, including streamed and interrupted calls with reported usage. A durable relay translates to v2 CloudEvents at `/api/v1/events` and keeps the v1 feed during migration. Preserve event ID, request ID and timestamp across retries; acknowledge each destination independently. Quarantine invalid records and replay by ID. Capture non-billable denials separately. v2 also accepts OTLP JSON at `/api/v1/logs`; use one ingest path per event.
4. **Settlement:** v2 stores usage and charges, updates balances and publishes flags. Track event lag, failed delivery, unmatched policies, stale flags and overshoot. Reconcile PostgreSQL against Redis after recovery. Admission is asynchronous: agree on maximum acceptable overshoot and lag before the pilot.

## 4. Convert policy without changing what users pay

| v1 behavior | Proposed v2 mapping and proof |
| --- | --- |
| Dollars and cache pricing | Fix `cost_to_bu=10^9` BU per USD for EnMaaS. Convert USD per million tokens to BU/token by multiplying by 1,000 and applying the importer’s rounding. Subtract included cache reads/writes from prompt tokens. Count reasoning once, whether included in completion or reported separately. Reject inconsistent totals. |
| Personal budgets | Resolve the effective v1 limit first: user override replaces summed role budgets or the global default; active credits add on top. Use `options.allocation: user` with identity collection enabled for equal-limit cohorts. Use disjoint subject sets. A shared balance would pool everyone’s allowance. |
| Overrides and credits | Example: a $600 default with a $900 override must allow $650 of spend. A matching $600 policy would still deny it. Keep one applicable dollar budget per principal. Preserve accrued spend on changes; test reassignment, expiry and renewal. If moving budgets resets spend, use stable individual budgets updated in place or block cutover. |
| Hosted models after dollar exhaustion | Restrict the hard dollar rate to paid resources. Include hosted usage in the independent token policy and prove it records zero dollar spend. No catch-all dollar rule for hosted models. A free rate alone does not override a hard denial. DeepSeek still requires a grant; AIBH can only narrow it. |
| Token safety net | Use a separate unit-rate budget over disjoint token counts, including hosted calls. Preserve the effective override, highest applicable role limit, credits and unlimited case. Never convert token charges to USD. Prove budget-filtered reporting counts free requests and does not duplicate requests across budgets; otherwise use the reporting projection. |

The reconciler dry-runs a versioned diff, then applies approved changes idempotently. Include new principals, key rotation, rate changes and expiring credits. A missing paid rate or unexplained unmetered request blocks promotion. Keep historical charges in v1; do not replay them at current rates. Use calendar-month renewal with `drain` and no debt carry unless explicitly configured otherwise.

### Parallel track: service accounts v1

[PR #13](https://github.com/redhat-et/enmaas-docs/pull/13) proceeds in parallel. **Authorize the actor; charge the payer.** The control plane keeps the SA UUID, owners, selected models and policy links. Metering checks the saved subset against live entitlements before every dispatch. Redis budget flags alone cannot grant model access.

| Dashboard journey | Model ceiling | v2 payer and migration unit |
| --- | --- | --- |
| Any user creates a personal SA | Owner’s current effective access, including AIBH | Owner’s existing dollar and token balances. Switch the owner, linked logins and all personal SAs together. |
| Admin creates a group SA | Linked reusable SA policy | Proposed independent balance per group SA using the policy limit. Never debit the creating admin or manager. |

Keep unready billing units on v1. New personal SAs follow their owner’s authority immediately. If #13 lands after the UI split, its screens and API clients land in the extracted components. [Identity translation and required tests](metering-v2/implementation.md#service-account-contract)

Preserve [persona dashboards, Free only and SA caps](metering-v2/implementation.md#service-account-contract). SA spend counts once against the parent; a narrower SA limit can block that agent while siblings continue. Verify all three dashboard scopes and cap decisions before moving a payer.

### End-to-end acceptance scenario

Use a test user with a paid model, a free hosted model and a small dollar budget. Keep the token cap above usage initially. Run the same fixture on v1 and v2 through Praxis, including a streamed response.

| Action | Expected result |
| --- | --- |
| Complete a paid call, then redeliver its event | One recorded request, one debit per applicable budget. My Usage, manager totals and AIR agree on USD. |
| Reach the dollar limit and wait for settlement | Next paid request is denied; the authorized free model still runs, consumes tokens and adds $0. |
| Restore spend capacity; apply AIBH hosted-only restriction | Paid access remains denied for policy reasons. Clearing the restriction restores only role-granted models. |
| Exhaust the token cap, then add a temporary credit | Both models are blocked by the cap; credit restores eligible access. Verify expiry and renewal. |
| Rotate a personal and a group SA key | Same actor and payer across rotation. Personal charges reduce the owner’s balance; group charges follow the linked policy. Disabled or out-of-subset calls are denied. |

Use a controlled hosted backend if stage lacks provider connectivity. Record policy-only results separately from successful real inference. Repeat with an authorized dogfood provider before claiming end-to-end coverage.

## 5. Delivery plan

Each numbered item is one proposed PR. Teams can develop in parallel. The count excludes this document, #13’s implementation and AppSRE promotion MRs. Assign a named lead per row at review.

| Phase / lead | PRs in dependency order | Exit evidence |
| --- | --- | --- |
| A · EnMaaS + product **(2)** | [01 API fixtures](metering-v2/implementation.md#p01) · [02 metering contracts](metering-v2/implementation.md#p02) | Same human and SA examples pass across teams. |
| B · Dashboard + EnMaaS **(5)** | [03 UI](metering-v2/implementation.md#p03) · [04 BFF](metering-v2/implementation.md#p04) · [05 v1 reader](metering-v2/implementation.md#p05) · [06 control APIs](metering-v2/implementation.md#p06) · [07 deployment](metering-v2/implementation.md#p07) | Existing UI works entirely through BFF on v1. |
| C · Metering + AppSRE **(4)** | [08 v2 stack](metering-v2/implementation.md#p08) · [09 auth](metering-v2/implementation.md#p09) · [10 policy sync](metering-v2/implementation.md#p10) · [11 parity](metering-v2/implementation.md#p11) | Clean install, rebuild and policy dry run pass. |
| D · Praxis + metering **(4)** | [12 identity](metering-v2/implementation.md#p12) · [13 delivery](metering-v2/implementation.md#p13) · [14 shadow](metering-v2/implementation.md#p14) · [15 cohort switch](metering-v2/implementation.md#p15) | End-to-end comparisons and failure drills pass. |
| E · EnMaaS + reporting **(4)** | [16 v2 reader](metering-v2/implementation.md#p16) · [17 history](metering-v2/implementation.md#p17) · [18 partners](metering-v2/implementation.md#p18) · [19 observability](metering-v2/implementation.md#p19) | Every screen, partner contract and alert has a tested source. |
| F · Release owners **(2)** | [20 cutover](metering-v2/implementation.md#p20) · [21 retirement](metering-v2/implementation.md#p21) | v2 is primary; historical reports still work. |

**Dependencies:** A precedes B and C. D starts against C’s stage stack. E starts with A’s fixtures and B’s interface. F requires B–E. Put reusable metering changes in `pricetag-metering:v2`, transitional changes on `main`, gateway work in `praxis-ai`, manifests in `EnMaaS-opps`. Track product gaps with companion RFEs. Decide where the UI, BFF and control APIs will live before PR 03.

### Friday maintenance windows

One reversible production change per eligible Friday. Rehearse in stage/dogfood first. Use separate stage and production `app-interface` MRs per release step (**18 planned promotion MRs** if all nine require both pins). Pin the verified merged Git SHA, review the full rendered delta from each environment’s current ref and record the prior ref. Keep SSO clients, callbacks and certificates environment-specific.

| Friday | Change | Evidence before advancing |
| --- | --- | --- |
| [1](metering-v2/rollouts.md#f01) | Deploy independent UI/BFF alongside v1 | SSO, logout, large groups, manager scope, keys and onboarding pass. |
| [2](metering-v2/rollouts.md#f02) | Switch dashboard traffic to BFF with legacy reader | Browser and partner fixtures match; route rollback rehearsed. |
| [3](metering-v2/rollouts.md#f03) | Deploy isolated v2 and sync definitions | Rates, effective budgets and tenant isolation verified. |
| [4](metering-v2/rollouts.md#f04) | Mirror new events; v1 remains authoritative | Replays, stream totals, free costs and paid charges reconcile. |
| [5](metering-v2/rollouts.md#f05) | Enable shadow admission | Compare actual vs proposed decisions by reason; test outages. |
| [6](metering-v2/rollouts.md#f06) | Enable BFF shadow comparisons and partner/exporter adapters | Cross-period totals, scope and peak-load latency pass. |
| [7](metering-v2/rollouts.md#f07) | Switch one opt-in human cohort | Same key, approved models, correct balances, tested return to v1. |
| [8](metering-v2/rollouts.md#f08) | Expand one eligible cohort at a time; repeat for SAs | Every cohort passes its own gates and renewal checks. |
| [9](metering-v2/rollouts.md#f09) | Stop v1 writes and retire old metering | No legacy clients; archive and recovery tested. |

> [!NOTE]
> Friday is the release window, not necessarily the billing boundary. Prefer an aligned period start. For a mid-period Friday, switch only if v2 has mirrored the entire current period from its opening balance and the balances reconcile, or a tested import exists. Never reset an in-progress budget. Repeat or hold a step when evidence is incomplete.

## 6. Go/no-go and rollback

- **Before production data:** prove caller authentication and tenant authorization on all v2 paths, including ingestion. Strip browser identity headers and derive them from the session. Keep v2 private; restrict Redis writes to metering. Header presence alone is insufficient.
- **Before switching authority:** reconcile a complete billing period by principal, model and provider. Require zero unexplained charge differences, missing events, duplicate settlements or access mismatches. Verify exact cap, renewal, late events, policy changes, replay, Redis rebuild and database recovery. Compare dashboard p95 and admission latency against agreed v1 baselines. Record thresholds and results in the release ticket.
- **During cutover:** store one versioned authority record per cohort with an effective instant. Praxis and BFF use the same record. Attribute in-flight requests consistently by recorded request start; reconcile late arrivals before closing a period. Only one system enforces and only one contributes to reported spend. At step 7 switch the pilot's dashboard, partner reports and exporter together with admission using that record.
- **Rollback:** on incorrect access, missing charges or breached thresholds, stop expansion. Restore the prior UI route or reader independently. For admission, drain outstanding deliveries and verify v1 balances before switching the cohort back; record the reversal instant. Keep both feeds current through the rollback window. After retirement, recovery uses v2 restore and replay, not a stale v1 balance.

## Design references

- [Tokenomics ADR](https://github.com/opendatahub-io/architecture-decision-records/pull/187) · [v2 implementation snapshot](https://github.com/redhat-et/pricetag-metering/tree/6da17b0) · [service and product test ownership](https://github.com/redhat-et/pricetag-metering/blob/6da17b0/docs/testing-requirements.md)
- [v2 API routes](https://github.com/redhat-et/pricetag-metering/blob/6da17b0/internal/server/server.go) · [allocation and subjects](https://github.com/redhat-et/pricetag-metering/blob/6da17b0/internal/api/model.go) · [policy matching](https://github.com/redhat-et/pricetag-metering/blob/6da17b0/internal/accounting/accounting.go) · [admission client](https://github.com/redhat-et/pricetag-metering/blob/6da17b0/metering-admission/src/admission/client.rs)
- [v1 dashboard data path](https://github.com/redhat-et/pricetag-metering/blob/18931a9/docs/dashboard-architecture.md) · [v1 quota resolution](https://github.com/redhat-et/pricetag-metering/blob/18931a9/internal/storage/quota.go) · [partner policy](https://github.com/redhat-et/pricetag-metering/blob/18931a9/docs/partner-user-api.md)
