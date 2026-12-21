# Friday runbook · one reversible change at a time

[Design](../2026-12-21-enmaas-metering-v2-migration.md) · [Implementation](implementation.md) · [Risks](risks.md) · [Dependencies](plan.yaml)

These are gates, not calendar commitments. Each Friday requires a separate decision. Stage first; production needs its own approval. Keep traffic on the last verified version when evidence is missing.

**Every window:** the release lead records the source PRs, verified full merge SHA, image digests, affected AppSRE components, prior environment pins and rollback owner. Review the rendered diff from each current pin, including route, TLS and policy changes. Capture staging evidence before opening the corresponding production promotion. Confirm the running versions on all replicas after reconciliation. Attach sanitized results to the release ticket.

### F01
**Parallel dashboard stack** · [P07](implementation.md#p07) · Dashboard · R01, R02

Deploy the UI, BFF and control APIs behind a restricted preview. Exercise login, callback, logout, large sessions, manager scope and keys. Confirm a stopped preview has no effect on Praxis or existing users. **Back out:** withdraw the preview and restore its deployment pins.

### F02
**Browser cutover** · [P05](implementation.md#p05) · Dashboard · R01, R02

Switch the browser paths together, including callback and static assets. Keep the v1 reader and one control writer. Compare chart totals, partner access and an audited admin edit. **Back out:** restore the previous route set and session owner, reconcile pending writes and sign in again if needed.

### F03
**Private v2 stack** · [P10](implementation.md#p10) · Metering + AppSRE · R03, R04

Verify storage restore, service identities and tenant isolation before syncing real definitions. Compare policy versions, hosted rates, overrides and credits. Check Redis rebuild against the ledger. **Back out:** pause sync, isolate v2 and retain its database for diagnosis. No admission change.

### F04
**Mirror settlement** · [P13](implementation.md#p13) · Event pipeline · R04, R05

Enable a second delivery destination with a recorded starting watermark. Compare paid, hosted and interrupted streams and redelivery. Require exact settled event sets and charge breakdowns at the common watermark. **Back out:** pause the v2 consumer, preserve its backlog and verify v1 delivery continues.

### F05
**Shadow admission** · [P14](implementation.md#p14) · Praxis · R03, R06

Read v2 flags on both gateway listeners and record decision differences without changing responses. Separate policy denials from budget denials. Verify hosted access at the dollar limit and denial at the token limit. Rehearse Redis failure in dogfood. **Back out:** disable shadow reads; verify normal v1 decisions and latency.

### F06
**Compare reports** · [P19](implementation.md#p19) · Reporting · R01, R07

Run the new readers in comparison mode with the same scope and cutoff. Include multi-page reports, manager changes, mixed cohorts, historical prices, AIR and service accounts. Keep only one published spend series. **Back out:** select the legacy readers and exporter; preserve comparison evidence.

### F07
**First human cohort** · [P20](implementation.md#p20) · Release lead · R04–R08

Require a complete reconciled billing period, approved lag and overshoot limits, and a tested rollback. Verify the current period starts from the same balance in both systems. Prepare a versioned switch for named opt-in principals. Activate only after gateway, BFF, AIR and exporter acknowledge the version. Compare the same key before and after; verify a v1 control user is unaffected. Check paid, free, restricted and exhausted cases.

**Back out:** pause affected admissions if correctness is uncertain. Drain to a common watermark, verify v1 balances, append a reversal interval and confirm every reader acknowledges it. Retain the original interval for history. If parity cannot be proven, keep the cohort paused and reconcile.

**SA gate:** [test matrix](implementation.md#service-account-contract). Select cohorts by payer. For a pilot owner, include every linked login and personal SA in activation and reversal. Ensure newly created accounts follow that authority. If personal SA parity is missing, exclude the whole payer from this pilot.

### F08
**Expand by cohort** · [P15](implementation.md#p15) · Release lead + SA owners · R06–R09

Repeat F07 for one cohort per approved window. Check renewal, budget overrides, multiple logins and partner restrictions. Verify owner-shared spend, linked group policy edits, rotation and denial on missing coverage or unselected models. **Back out:** reverse the entire affected billing unit using F07. Unready units stay on v1 and block F09.

### F09
**Retire v1** · [P21](implementation.md#p21) · AppSRE + reporting · R08, R09

Require all principals on v2, no live legacy callers, a completed renewal on v2 and an approved end to rollback coverage. Drain both queues, archive v1, verify historical queries and rehearse v2 recovery. Stop legacy consumers and workers. Check inference, dashboard and partner reports with v1 stopped before removing obsolete routes.

**Recovery boundary:** before stopping the mirror, F07 reversal is available. After the final watermark, recover v2 from its backup and replay retained events. Re-enabling an outdated v1 writer would misstate balances.
