# Migration risks and review evidence

[Design](../2026-12-21-enmaas-metering-v2-migration.md) · [PR cards](implementation.md) · [Rollouts](rollouts.md) · [Plan data](plan.yaml)

## Risk register

🔴 **Stop** the affected promotion or cohort. 🟠 **Hold expansion** until the owner verifies recovery. Severity is proposed; status requires release evidence.

| Risk | How to detect it | Owner and action |
| --- | --- | --- |
| 🔴 R01 · Wrong reporting scope | Same report returns another team’s data after a role or country change | BFF: stop affected reads, clear scoped caches, compare P01 fixtures. |
| 🔴 R02 · Browser lockout | Callback, certificate or logout differs across replicas | Dashboard: restore the previous route set; check the actual login journey, not only readiness. |
| 🔴 R03 · Missing budget coverage | Expected policy has no matching identity/resource; reader reports allow | Praxis: compare the coverage inventory with synced policy versions. Do not infer coverage from an allow flag. |
| 🔴 R04 · Incorrect charge | Paid rate missing, hosted spend nonzero, credit reset or duplicate dollar budgets | Metering: stop cohort changes and compare event dimensions and rate versions. Correct via audited reconciliation. |
| 🔴 R05 · Lost or duplicate usage | Event ID sets differ after both destinations acknowledge the same watermark | Pipeline: retain the queue, reconcile attempts and replay only missing deliveries. |
| 🟠 R06 · Stale admission | Lag, missing flags or overshoot exceeds the signed threshold | Praxis/SRE: stop expansion; roll back an affected cohort per F07 if decisions are incorrect. |
| 🟠 R07 · Report regression | BFF p95 exceeds baseline tolerance, pagination drops groups or exporter totals drift | Reporting: restore the prior reader where authoritative; otherwise suspend the affected view until corrected. |
| 🔴 R08 · Split authority | Gateway and readers report different authority versions for the same request | Release lead: hold activation or pause the cohort, drain and reconcile per F07. |
| 🔴 R09 · Wrong payer or model access | Personal SA gets a new balance, group SA charges a manager, or disabled/unselected calls run | Identity + metering: pause the payer cohort, reconcile actor and payer IDs and repeat the [SA contract](implementation.md#service-account-contract). |

## Accounting fixture

Synthetic example for [P02](implementation.md#p02). Assume the provider includes cached input in prompt tokens and reasoning in completion tokens. Input 100 includes 20 cache reads and 10 writes; output 40 includes 15 reasoning tokens. For providers with different conventions normalize **before** using this fixture.

| Disjoint field | Tokens | Example BU/token | BU |
| --- | ---: | ---: | ---: |
| Input | 70 | 1,000 | 70,000 |
| Cache read | 20 | 100 | 2,000 |
| Cache write | 10 | 1,250 | 12,500 |
| Visible output | 25 | 2,000 | 50,000 |
| Reasoning | 15 | 2,000 | 30,000 |

Expected: **one request, 140 tokens, 164,500 monetary BU ($0.0001645)**. A separate token budget consumes 140 units. Replaying the same event changes neither balance. A hosted version consumes 140 token units and zero monetary BU. A pre-dispatch denial consumes neither. Compare integers before formatting dollars.

## Open decisions

| By | Decision owner | Evidence required |
| --- | --- | --- |
| P03 | Dashboard + MaaS | Separate build/release homes, BFF ownership and a route inventory with one owner per write. |
| F03 | Product + AppSRE | Tenant authentication, retention, restore and Redis access agreed; test results attached. |
| F04 | Metering | Approve conversion, rounding, timestamp and billable-attempt rules. Prove a delayed event crossing a rate change retains the correct price or hold rollout. |
| F05 | Praxis + SRE | Record measured v1 p95, permitted regression, maximum lag, overshoot and human fallback policy. Blank thresholds block promotion. |
| F07 | Release lead | Confirm payer-level authority intervals, personal SA coverage, mid-period balance proof, cohort list, rollback owner and acceptable recovery point. |
| F08 | Service-account owners | Confirm stable SA identity and behavior when policy, balance or Redis is unavailable. |

## Review protocol

For an AI-assisted review, start with [plan.yaml](plan.yaml). Select a `Pxx` or `Fxx` and follow its prerequisites recursively. Open the corresponding heading in the linked document. Use the [source references](../2026-12-21-enmaas-metering-v2-migration.md#design-references) as a baseline; compare against the actual pinned revision before claiming support.

> Review the selected item against its acceptance criteria and linked risks. Trace one request from identity through Praxis admission, settlement and dashboard reporting. Compare it with one denied request. Report **verified**, **missing** or **unknown** for each gate, citing a file and revision or test result. Name the earliest blocked window, owner, and smallest next change. Distinguish proposed work from shipped code. Missing evidence is unknown, never a pass. Do not perform a rollout as part of review.

Record results in the release ticket: `item | revision | environment | evidence | verdict | risk | owner | rollback tested`. Keep production identities and credentials out of the shared plan.
